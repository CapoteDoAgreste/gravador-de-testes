Remember to create and copy following packages:
mkdir -p AppDir/usr/lib
cp /usr/lib/x86_64-linux-gnu/libpython3.9.so.1.0 AppDir/usr/lib/
mkdir -p AppDir/usr/bin
cp -r dist/GravadorDePassos/* AppDir/usr/bin

to compile python:
pyinstaller --onefile --windowed --name "GravadorDePassos" gravador_passos.py

to compile appimage:
ARCH=x86_64 ./linuxdeploy-x86_64.AppImage \
    --appdir AppDir \
    -e dist/GravadorDePassos \
    -e /usr/bin/gnome-screenshot \
    -d gravador_de_passos.desktop \
    -i icone.png \
    --output appimage