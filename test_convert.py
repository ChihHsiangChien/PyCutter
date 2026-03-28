import svgpathtools
import math

class SVGConverter:
    SCALE = 40.0
    @staticmethod
    def parse_dim(dim_str):
        if not dim_str: return None
        dim_str = dim_str.strip().lower()
        if dim_str.endswith('mm'): return float(dim_str[:-2])
        elif dim_str.endswith('cm'): return float(dim_str[:-2]) * 10
        elif dim_str.endswith('in'): return float(dim_str[:-2]) * 25.4
        elif dim_str.endswith('px'): return float(dim_str[:-2]) * 0.264583
        try: return float(dim_str)
        except: return None

    @staticmethod
    def convert(svg_file, curve_smoothness=0.5):
        paths, attributes, svg_attributes = svgpathtools.svg2paths2(svg_file)
        page_w = SVGConverter.parse_dim(svg_attributes.get('width'))
        page_h = SVGConverter.parse_dim(svg_attributes.get('height'))
        if not page_w or not page_h:
            vb = svg_attributes.get('viewBox', '').split()
            if len(vb) == 4:
                page_w = float(vb[2])
                page_h = float(vb[3])
        
        segments = []
        for path in paths:
            if len(path) == 0: continue
            current_points = []
            for segment in path:
                length = segment.length()
                if length < 1e-6: continue
                if isinstance(segment, svgpathtools.Line):
                    if not current_points: current_points.append(segment.start)
                    current_points.append(segment.end)
                else:
                    num_points = max(2, int(length / curve_smoothness))
                    if not current_points: current_points.append(segment.point(0))
                    for i in range(1, num_points + 1):
                        current_points.append(segment.point(i / num_points))
            if current_points:
                coords = [(p.real * SVGConverter.SCALE, -p.imag * SVGConverter.SCALE) for p in current_points]
                segments.append(coords)
        return segments, page_w, page_h

try:
    segs, pw, ph = SVGConverter.convert('1.svg')
    print(f"Success! Page: {pw}x{ph}, Segments: {len(segs)}")
except Exception as e:
    import traceback
    traceback.print_exc()
