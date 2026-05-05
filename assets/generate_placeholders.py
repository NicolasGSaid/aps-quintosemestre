"""
Script para gerar imagens placeholder com tema ambiental.
Execute: python -m assets.generate_placeholders
"""
from PIL import Image, ImageDraw, ImageFont
import os


def create_gradient(width, height, color1, color2):
    """Cria imagem com gradiente vertical."""
    img = Image.new("RGB", (width, height))
    for y in range(height):
        r = int(color1[0] + (color2[0] - color1[0]) * y / height)
        g = int(color1[1] + (color2[1] - color1[1]) * y / height)
        b = int(color1[2] + (color2[2] - color1[2]) * y / height)
        for x in range(width):
            img.putpixel((x, y), (r, g, b))
    return img


def main():
    assets_dir = os.path.dirname(__file__)

    # bg_login.png - Gradiente verde/azul com texto
    img = create_gradient(900, 600, (26, 82, 118), (45, 80, 22))
    draw = ImageDraw.Draw(img)
    draw.text((350, 50), "Rio Tietê", fill=(255, 255, 255, 180))
    draw.text((300, 80), "Monitoramento Ambiental", fill=(200, 200, 200, 150))
    img.save(os.path.join(assets_dir, "bg_login.png"))

    # bg_chat.png - Gradiente mais escuro
    img = create_gradient(900, 600, (22, 33, 62), (26, 26, 46))
    draw = ImageDraw.Draw(img)
    img.save(os.path.join(assets_dir, "bg_chat.png"))

    # bg_file.png - Gradiente azul escuro
    img = create_gradient(900, 600, (26, 26, 46), (22, 33, 62))
    img.save(os.path.join(assets_dir, "bg_file.png"))

    print("✅ Imagens placeholder geradas em:", assets_dir)


if __name__ == "__main__":
    main()
