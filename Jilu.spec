import sys
from pathlib import Path
from PyInstaller.utils.hooks import collect_submodules, collect_dynamic_libs
from PIL import Image, ImageDraw

mac = sys.platform == 'darwin'
version = Path('VERSION').read_text('ascii').strip()
icon = Image.new('RGBA', (1024, 1024))
draw = ImageDraw.Draw(icon)
draw.rounded_rectangle((54, 54, 970, 970), 208, '#5046e5')
draw.rounded_rectangle((236, 239, 787, 785), 91, outline='white', width=55)
draw.rectangle((465, 455, 825, 830), '#5046e5')
draw.polygon([(445,430),(838,570),(682,633),(802,761),(746,816),(621,690),(574,849)], fill='white')
icon_path = Path('build') / ('Jilu.icns' if mac else 'Jilu.ico')
icon_path.parent.mkdir(exist_ok=True)
icon.save(icon_path)

hidden = ['uvicorn.loops.asyncio', 'uvicorn.protocols.http.h11_impl',
          'uvicorn.lifespan.on', 'uvicorn.logging', 'PIL.JpegImagePlugin',
          'pynput.keyboard._dummy', 'pynput.mouse._dummy']
libs = []
if mac:
    hidden += ['pynput.keyboard._darwin', 'pynput.mouse._darwin', 'AppKit', 'Quartz',
               'ApplicationServices', 'Foundation', 'objc']
else:
    import comtypes.client
    comtypes.client.GetModule('UIAutomationCore.dll')
    hidden += collect_submodules('comtypes.gen') + ['pynput.keyboard._win32', 'pynput.mouse._win32']
    libs += collect_dynamic_libs('uiautomation')

a = Analysis(['launcher.py'], pathex=[], binaries=libs,
             datas=[('dist', 'dist'), ('VERSION', '.'), ('README.md', '.')],
             hiddenimports=hidden, excludes=['pytest', 'IPython', 'matplotlib', 'scipy'])
pyz = PYZ(a.pure)
exe = EXE(pyz, a.scripts, [], exclude_binaries=True, name='Jilu', console=False,
          icon=str(icon_path), upx=False, strip=False)
coll = COLLECT(exe, a.binaries, a.datas, name='Jilu', upx=False, strip=False)
if mac:
    bundle = BUNDLE(coll, name='Jilu.app', icon=str(icon_path),
                    bundle_identifier='com.test11221122.jilu',
                    version=version,
                    info_plist={
                        'CFBundleDisplayName': '迹录',
                        'CFBundleShortVersionString': version,
                        'NSHighResolutionCapable': True,
                        'NSMicrophoneUsageDescription': '仅在开启麦克风录制或测试音量时采集音频。',
                        'NSScreenCaptureUsageDescription': '录制用户选择的桌面操作示范。',
                        'NSAppleEventsUsageDescription': '读取示范操作的前台应用信息。',
                    })
