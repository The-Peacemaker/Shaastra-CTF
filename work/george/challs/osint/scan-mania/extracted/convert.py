from pillow_heif import register_heif_opener
from PIL import Image
register_heif_opener()
for name, out in [(r'Pictures\flag','flag_view.jpg'), (r'Pictures\window.png','window_view.jpg')]:
    im = Image.open(name)
    print(name, im.size, im.mode)
    im.thumbnail((1200,1200))
    im.save(out, quality=85)
    print('saved', out)
