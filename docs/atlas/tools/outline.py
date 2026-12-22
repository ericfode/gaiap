import io
import sys
from pathlib import Path
from xml.etree import ElementTree

import uharfbuzz
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.ttLib import TTFont

SVG = '{http://www.w3.org/2000/svg}'
FONT = Path(__file__).parent.parent / 'fonts' / 'overpass.woff2'


def main():
    ElementTree.register_namespace('', SVG[1:-1])
    drawing = ElementTree.fromstring(sys.stdin.read())
    letters = Letters(FONT)
    for parent in list(drawing.iter()):
        for place, child in enumerate(list(parent)):
            if child.tag == f'{SVG}text':
                parent[place] = letters.outlined(child)
    drawing.insert(0, letters.shapes())
    sys.stdout.write(ElementTree.tostring(drawing, encoding='unicode') + '\n')


class Letters:
    def __init__(self, path):
        font, plain = TTFont(path), io.BytesIO()
        font.flavor = None
        font.save(plain)
        self.face = uharfbuzz.Face(plain.getvalue())
        self.fonts, self.names, self.paths = {}, {}, {}

    def outlined(self, text):
        size, weight = float(text.get('font-size')), int(text.get('font-weight'))
        glyphs, wide = self.shaped(''.join(text.itertext()), weight)
        left = float(text.get('x')) - wide * size / self.face.upem * {'start': 0, 'middle': 0.5, 'end': 1}[text.get('text-anchor', 'start')]
        scale = f'{size / self.face.upem:.5f}'.rstrip('0')
        group = ElementTree.Element(f'{SVG}g', {'transform': f'translate({left:.2f} {float(text.get("y")):.2f}) scale({scale} -{scale})', 'fill': text.get('fill')})
        for name, at in glyphs:
            ElementTree.SubElement(group, f'{SVG}use', {'href': f'#{name}', **({'x': str(at)} if at else {})})
        return group

    def shaped(self, text, weight):
        font, line, at, glyphs = self.font(weight), uharfbuzz.Buffer(), 0, []
        line.add_str(text)
        line.guess_segment_properties()
        uharfbuzz.shape(font, line, {'tnum': True})
        for info, place in zip(line.glyph_infos, line.glyph_positions):
            name = self.name(font, weight, info.codepoint)
            if name:
                glyphs.append((name, at + place.x_offset))
            at += place.x_advance
        return glyphs, at

    def font(self, weight):
        if weight not in self.fonts:
            self.fonts[weight] = uharfbuzz.Font(self.face)
            self.fonts[weight].set_variations({'wght': weight})
        return self.fonts[weight]

    def name(self, font, weight, glyph):
        key = (weight, glyph)
        if key not in self.names:
            pen = SVGPathPen(None, ntos=lambda number: str(round(number)))
            font.draw_glyph_with_pen(glyph, pen)
            path = pen.getCommands()
            self.names[key] = f'l{len(self.paths)}' if path else None
            if path:
                self.paths[self.names[key]] = path
        return self.names[key]

    def shapes(self):
        shapes = ElementTree.Element(f'{SVG}defs')
        for name, path in self.paths.items():
            ElementTree.SubElement(shapes, f'{SVG}path', {'id': name, 'd': path})
        return shapes


main()
