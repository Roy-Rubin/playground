"""End-to-end Chrome check for Beat Bear's simple and advanced layouts.

Run a headless Chrome with --remote-debugging-port=9223 and a dedicated
--user-data-dir, then execute: python tests/browser_smoke.py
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
    """Exercise real browser controls at mobile and desktop viewports."""
    with httpx.Client(trust_env=False) as http:
        for _ in range(100):
            try:
                if http.get('http://127.0.0.1:8765').status_code == 200:
                    break
            except httpx.ConnectError:
                pass
            await asyncio.sleep(.1)
        else:
            raise AssertionError('Beat Bear did not start')
        for _ in range(100):
            try:
                target = http.put('http://127.0.0.1:9223/json/new?about:blank').json()
                break
            except httpx.ConnectError:
                await asyncio.sleep(.1)
        else:
            raise AssertionError('Headless Chrome debugging port did not start')

    async with websockets.connect(target['webSocketDebuggerUrl'], max_size=None) as ws:
        sequence = 0
        exceptions = []

        async def call(method, params=None):
            nonlocal sequence
            sequence += 1
            await ws.send(json.dumps({'id': sequence, 'method': method, 'params': params or {}}))
            while True:
                message = json.loads(await asyncio.wait_for(ws.recv(), 15))
                if message.get('method') == 'Runtime.exceptionThrown':
                    exceptions.append(message['params'])
                if message.get('id') == sequence:
                    assert 'error' not in message, message
                    return message.get('result', {})

        async def js(script):
            result = await call('Runtime.evaluate', {
                'expression': script, 'returnByValue': True, 'awaitPromise': True,
            })
            assert 'exceptionDetails' not in result, result
            return result['result'].get('value')

        async def wait(script):
            for _ in range(100):
                if await js(script):
                    return
                await asyncio.sleep(.05)
            raise AssertionError(f'Timed out: {script}')

        async def click(selector):
            assert await js(f'document.querySelector({json.dumps(selector)}) !== null')
            await js(f'document.querySelector({json.dumps(selector)}).click()')

        async def key(name, code, virtual):
            for event in ['keyDown', 'keyUp']:
                await call('Input.dispatchKeyEvent', {
                    'type': event, 'key': name, 'code': code,
                    'windowsVirtualKeyCode': virtual,
                })

        await call('Runtime.enable')
        await call('Page.enable')
        await call('Emulation.setDeviceMetricsOverride', {
            'width': 1100, 'height': 800, 'deviceScaleFactor': 1, 'mobile': False,
        })
        await call('Page.navigate', {'url': 'http://127.0.0.1:8765'})
        await wait("document.querySelectorAll('.beat-row .beat').length === 4 && !!window.rhythmToy")
        await wait("typeof window.emitEvent === 'function'")

        assert await js("document.querySelector('.speed-readout').innerText === '100'")
        assert await js("document.querySelectorAll('.advanced-panel .count-button').length === 2")
        assert await js("document.querySelector('.advanced-panel').offsetParent === null")
        assert await js("document.querySelector('.app-footer .help-button') !== null")

        await click('.main-controls .speed-button:last-child')
        await wait("document.querySelector('.speed-readout').innerText === '110'")
        await js("document.activeElement.blur()")
        await key('ArrowDown', 'ArrowDown', 40)
        await wait("document.querySelector('.speed-readout').innerText === '100'")
        await key(' ', 'Space', 32)
        await wait("document.querySelector('.play-button').innerText.includes('Pause')")
        await key(' ', 'Space', 32)
        await wait("document.querySelector('.play-button').innerText.includes('Play')")
        print('PASS BPM buttons, keyboard shortcuts and playback')

        await click('.more-button')
        await wait("document.querySelector('.advanced-panel').offsetParent !== null")
        await click('.count-button:first-child')
        await wait("document.querySelectorAll('.beat-row .beat').length === 3")
        await click('.play-button')
        await wait("document.querySelector('.play-button').innerText.includes('Pause')")
        await click('.more-button')
        await wait("document.querySelectorAll('.beat-row .beat').length === 4")
        assert await js("document.querySelector('.advanced-panel').offsetParent === null")
        assert await js("document.querySelector('.play-button').innerText.includes('Pause')")
        await click('.play-button')
        print('PASS expanded 3-beat mode, 4-beat reset, uninterrupted playback')

        await click('.help-button')
        await wait("document.querySelector('.parent-dialog') !== null")
        await click('.parent-dialog button')
        print('PASS parent information dialog')

        for width, height, label in [
            (390, 844, 'mobile'),
            (1100, 800, 'desktop'),
        ]:
            await call('Emulation.setDeviceMetricsOverride', {
                'width': width, 'height': height, 'deviceScaleFactor': 1,
                'mobile': width < 500,
            })
            await asyncio.sleep(.2)
            assert await js("document.documentElement.scrollWidth <= innerWidth + 1"), label
            assert await js("document.documentElement.scrollHeight <= innerHeight + 1"), label
            assert await js("""[...document.querySelectorAll(
                '.beat-row .beat, .main-controls button, .more-button, .app-footer button'
            )].every(el => { const r = el.getBoundingClientRect();
              return r.top >= -1 && r.bottom <= innerHeight + 1 &&
                r.left >= -1 && r.right <= innerWidth + 1; })"""), label
            screenshot = await call('Page.captureScreenshot')
            output = Path(__file__).resolve().parents[1] / 'ui-reference' / f'beat-bear-{label}.png'
            output.parent.mkdir(parents=True, exist_ok=True)
            output.write_bytes(base64.b64decode(screenshot['data']))
            print(f'PASS {label} visible controls/no scrolling; screenshot: {output}')
            await click('.more-button')
            await asyncio.sleep(.1)
            assert await js("document.documentElement.scrollHeight <= innerHeight + 1"), f'{label} More'
            await click('.more-button')

        assert not exceptions, exceptions
        print('PASS no uncaught browser exceptions')
        await call('Page.close')

if __name__ == '__main__':
    errors = tempfile.TemporaryFile(mode='w+')
    server = subprocess.Popen([
        sys.executable, '-c',
        'from nicegui import ui; original = ui.run; '
        'ui.run = lambda **kw: original(**kw, port=8765, show=False); '
        'from rhythm_toy.app import main; main()',
    ], cwd=Path(__file__).resolve().parents[1], stdout=subprocess.DEVNULL,
       stderr=errors)
    try:
        asyncio.run(review())
        errors.seek(0)
        log = errors.read()
        assert 'Traceback' not in log and 'ERROR:' not in log, log
        print('PASS no server exceptions')
    finally:
        server.terminate()
        server.wait(timeout=10)
        errors.close()
