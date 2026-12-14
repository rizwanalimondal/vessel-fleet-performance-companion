"""Exercise 8.3: Figures 8.1 and 8.3 converted to greyscale, and the grey level of each colour used.
Run misleading_trend.py and honest_chart.py first, which save the two figures in results."""
from matplotlib.colors import to_rgb
from PIL import Image


def grey(colour):
    """Luminance on a scale of 0 (black) to 255 (white), as ITU-R BT.601 and Pillow's 'L' mode compute it."""
    red, green, blue = to_rgb(colour)
    return round(255 * (0.299 * red + 0.587 * green + 0.114 * blue))


for name in ["shearwater_trendline", "fig_8_3_shearwater"]:
    Image.open(f"results/{name}.png").convert("L").save(f"results/{name}_grey.png")

print("Figure 8.1: points tab:blue", grey("tab:blue"), "line tab:red", grey("tab:red"))
print("Figure 8.3: points 0.72", grey("0.72"), "lines black", grey("black"))
