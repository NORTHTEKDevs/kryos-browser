#!/bin/sh
# t.sh page width height scroll: draw a page to test/out.png without a window
./browser.exe --shot "$1" test/out.bmp $2 $3 $4 && python -c "
from PIL import Image; Image.open('test/out.bmp').save('test/out.png')"
