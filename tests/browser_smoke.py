"""Chrome integration check, using existing project dependencies.

Start Chrome with --headless --remote-debugging-port=9223 and a temporary
--user-data-dir, then run: uv run python tests/browser_smoke.py
Starts an isolated app on port 8765; leaves the normal app on 8080 alone.
"""

import asyncio
import base64
import json
from pathlib import Path
import subprocess
import sys
import tempfile

import httpx
import websockets


async def review():
    with httpx.Client(trust_env=False) as http:
        for _ in range(100):
            try:
                if http.get('http://127.0.0.1:8765').status_code == 200:
                    break
            except httpx.ConnectError:
                pass
            await asyncio.sleep(.1)
        else:
            raise AssertionError('Preview did not start')
        target = http.put('http://127.0.0.1:9223/json/new?about:blank').json()

    async with websockets.connect(target['webSocketDebuggerUrl'], max_size=None) as ws:
        sequence = 0
        errors = []

        async def call(method, params=None):
            nonlocal sequence
            sequence += 1
            await ws.send(json.dumps({'id': sequence, 'method': method, 'params': params or {}}))
            while True:
                message = json.loads(await asyncio.wait_for(ws.recv(), 15))
                if message.get('method') == 'Runtime.exceptionThrown':
                    errors.append(message['params'])
                if message.get('id') == sequence:
                    assert 'error' not in message, message
                    return message.get('result', {})

        async def js(code):
            result = await call('Runtime.evaluate', {
                'expression': code, 'returnByValue': True, 'awaitPromise': True,
            })
            assert 'exceptionDetails' not in result, result
            return result['result'].get('value')

        async def wait(code):
            for _ in range(100):
                if await js(code):
                    return
                await asyncio.sleep(.05)
            raise AssertionError(f'UI condition timed out: {code}')

        async def click(selector):
            point = await js(f'''(() => {{
                const el = document.querySelector({json.dumps(selector)});
                el.scrollIntoView({{block:'center', inline:'nearest'}});
                const r = el.getBoundingClientRect();
                return {{x:r.x+r.width/2, y:r.y+r.height/2}};
            }})()''')
            for kind in ['mousePressed', 'mouseReleased']:
                await call('Input.dispatchMouseEvent', {'type': kind, **point, 'button': 'left', 'clickCount': 1})

        async def key(name, code, virtual):
            for kind in ['keyDown', 'keyUp']:
                await call('Input.dispatchKeyEvent', {
                    'type': kind, 'key': name, 'code': code,
                    'windowsVirtualKeyCode': virtual,
                })

        await call('Runtime.enable')
        await call('Page.enable')
        await call('Page.addScriptToEvaluateOnNewDocument', {'source': '''
            const NativeAudioContext = window.AudioContext;
            window.__audioContexts = [];
            window.AudioContext = class extends NativeAudioContext {
                constructor(...args) { super(...args); window.__audioContexts.push(this); }
            };
        '''})
        await call('Emulation.setDeviceMetricsOverride', {
            'width': 1100, 'height': 1100, 'deviceScaleFactor': 1, 'mobile': False,
        })
        await call('Page.navigate', {'url': 'http://127.0.0.1:8765'})
        await wait("document.querySelectorAll('.beat-row .beat').length === 4 && !!window.rhythmToy")
        await wait("typeof window.emitEvent === 'function'")
        await asyncio.sleep(.5)
        assert await js("document.querySelector('.keyboard-hints').innerText.includes('Space')")
        assert await js("document.querySelectorAll('.beat-direction').length === 4")
        assert await js("document.querySelector('.beat-row .beat').getAttribute('aria-label').includes('Strong')")
        assert await js("getComputedStyle(document.querySelector('.beat-row .beat.accent')).backgroundColor !== getComputedStyle(document.querySelector('.beat-row .beat.off')).backgroundColor")
        assert await js("document.querySelector('.speed-button').getBoundingClientRect().height >= 62")
        print('PASS visible shortcuts, numbered arrows, distinct state colors, large controls')

        await click('.faster-button')
        await wait("document.querySelector('.speed-readout').innerText === '105'")
        await js("document.activeElement.blur()")
        await key('ArrowDown', 'ArrowDown', 40)
        await wait("document.querySelector('.speed-readout').innerText === '100'")
        await key(' ', 'Space', 32)
        await wait("document.querySelector('.big-button').innerText.includes('Pause')")
        await wait("document.querySelectorAll('.beat-row .beat.playing').length === 1")
        assert await js("window.__audioContexts[0].state === 'running'")
        await click('.beat-row .beat.off')
        await wait("document.querySelectorAll('.beat-row .beat.normal').length === 1")
        assert await js("getComputedStyle(document.querySelector('.beat-row .beat.normal')).backgroundColor !== getComputedStyle(document.querySelector('.beat-row .beat.off')).backgroundColor")
        await click('.beat-row .beat.normal')
        await wait("document.querySelectorAll('.beat-row .beat.accent').length === 2")
        await click('.beat-step:nth-child(2) .beat')
        await wait("document.querySelectorAll('.beat-row .beat.accent').length === 1 && document.querySelectorAll('.beat-row .beat.normal').length === 0")
        await js('document.activeElement.blur()')
        await key(' ', 'Space', 32)
        await wait("document.querySelector('.big-button').innerText.includes('Play')")
        await wait("document.querySelectorAll('.beat-row .beat.playing').length === 0")
        print('PASS mouse/keyboard speed, Space play/pause, active beat, live mode editing')

        # A focused native button must receive exactly its own Space activation.
        await js("document.querySelector('.faster-button').focus()")
        await key(' ', 'Space', 32)
        await wait("document.querySelector('.speed-readout').innerText === '105'")
        assert await js("document.querySelector('.big-button').innerText.includes('Play')")
        await js("document.activeElement.blur()")
        for _ in range(30):
            await key('ArrowLeft', 'ArrowLeft', 37)
        await wait("document.querySelector('.speed-readout').innerText === '40'")
        assert await js("document.querySelector('.slower-button').disabled")
        for _ in range(35):
            await key('ArrowRight', 'ArrowRight', 39)
        await wait("document.querySelector('.speed-readout').innerText === '200'")
        assert await js("document.querySelector('.faster-button').disabled")
        print('PASS native button Space and BPM bounds/disabled controls')

        await js("document.querySelectorAll('.count-button')[1].click()")
        await wait("document.querySelectorAll('.beat-row .beat').length === 3")
        await call('Emulation.setDeviceMetricsOverride', {
            'width': 390, 'height': 844, 'deviceScaleFactor': 1, 'mobile': True,
        })
        await asyncio.sleep(.2)
        assert await js('document.documentElement.scrollWidth <= innerWidth + 1')
        assert await js("getComputedStyle(document.querySelector('.speed-controls')).display === 'grid'")
        assert await js("getComputedStyle(document.querySelector('.beat-row .beat')).textTransform === 'none'")
        assert await js("getComputedStyle(document.querySelector('.beat-row .beat')).paddingLeft === '0px'")
        await click('.big-button')
        await wait("document.querySelectorAll('.beat-row .beat.playing').length === 1")
        await click('.big-button')
        await wait("document.querySelector('.big-button').innerText.includes('Play')")
        print('PASS short measure, mobile overflow containment and playback state')

        # Opening the optional activity swaps patterns and starts both tracks together.
        await click('.together-card .q-item')
        await wait("!document.querySelector('.make-card').offsetParent")
        assert await js("document.querySelectorAll('.together-beat').length === 3")
        assert await js("document.querySelectorAll('.click-marker').length === 4")
        await click('.big-button')
        await wait("!!document.querySelector('.click-marker.playing') && !!document.querySelector('.together-beat.playing')")
        await click('.together-beat.normal')
        await wait("document.querySelectorAll('.together-beat.accent').length === 2")
        await click('.big-button')
        await wait("document.querySelector('.big-button').innerText.includes('Play')")
        assert await js("!document.querySelector('.click-marker.playing')")
        assert await js('document.documentElement.scrollWidth <= innerWidth + 1')
        print('PASS together mode, two tracks, playback, live editing and mobile overflow')
        await click('.reset-button')
        await js("document.activeElement.blur()")
        for _ in range(20):
            await key('ArrowDown', 'ArrowDown', 40)
        await wait("document.querySelector('.speed-readout').innerText === '100'")
        await asyncio.sleep(0.5)

        for width, height, label in [(390, 844, 'mobile'), (1100, 1100, 'desktop')]:
            await call('Emulation.setDeviceMetricsOverride', {
                'width': width, 'height': height, 'deviceScaleFactor': 1, 'mobile': width < 500,
            })
            await js('scrollTo(0, 0); document.querySelector(".beat-row").scrollLeft = 0')
            result = await call('Page.captureScreenshot', {'captureBeyondViewport': True})
            path = Path(tempfile.gettempdir()) / f'rhythm-{label}.png'
            path.write_bytes(base64.b64decode(result['data']))
            print(f'Screenshot: {path}')

        # Render the actual audio graph, rather than checking only mocked gain calls.
        source = (Path(__file__).resolve().parents[1] / 'src/rhythm_toy/audio.js').read_text()
        audio = await js(f'''(async () => {{
            const Original = window.AudioContext;
            const results = {{}};
            for (const kind of ['off','normal','accent','together']) {{
                const ctx = new OfflineAudioContext(1, 22050, 44100);
                // Offline contexts begin suspended until rendering, but scheduling
                // needs no gesture/resume. Keep the actual native audio graph.
                window.AudioContext = function() {{ return {{
                    state: 'running', get currentTime() {{ return ctx.currentTime; }},
                    destination: ctx.destination,
                    createOscillator: ctx.createOscillator.bind(ctx),
                    createGain: ctx.createGain.bind(ctx),
                }}; }};
                (0, eval)({json.dumps(source)});
                if (kind === 'together') await window.rhythmToy.startTogether(['accent', 'normal', 'normal'], 4, 200);
                else await window.rhythmToy.start([kind], 200);
                const buffer = await ctx.startRendering();
                window.rhythmToy.stop();
                const samples = buffer.getChannelData(0);
                const peak = Math.max(...samples.map(Math.abs));
                const rms = Math.sqrt(samples.reduce((sum, x) => sum+x*x, 0) / samples.length);
                results[kind] = {{peak, rms}};
            }}
            window.AudioContext = Original;
            return results;
        }})()''')
        assert audio['off']['peak'] == 0, audio
        assert .2 < audio['normal']['peak'] < 1, audio
        assert audio['normal']['rms'] > .05, audio
        assert audio['normal']['rms'] < audio['accent']['rms'] < 1, audio
        assert audio['accent']['peak'] < 1, audio
        assert .2 < audio['together']['peak'] < 1, audio
        assert not errors, errors
        print('PASS actual OfflineAudioContext renders: ' + json.dumps(audio))
        print('PASS no uncaught browser errors')
        await call('Page.close')


if __name__ == '__main__':
    server_errors = tempfile.TemporaryFile(mode='w+')
    server = subprocess.Popen([
        sys.executable, '-c',
        'from nicegui import ui; run = ui.run; '
        'ui.run = lambda **kw: run(**kw, port=8765, show=False); '
        'from rhythm_toy.app import main; main()',
    ], cwd=Path(__file__).resolve().parents[1], stdout=subprocess.DEVNULL, stderr=server_errors)
    try:
        asyncio.run(review())
        server_errors.seek(0)
        log = server_errors.read()
        assert 'Traceback' not in log and 'ERROR:' not in log, log
        print('PASS no server-side exceptions during interactions')
    finally:
        server.terminate()
        server.wait(timeout=10)
        server_errors.close()
