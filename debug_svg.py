import svgpathtools
paths, attributes = svgpathtools.svg2paths('1.svg')
print(f"Number of paths found: {len(paths)}")
for i, path in enumerate(paths):
    print(f"Path {i} length: {len(path)}")
    for seg in path:
        print(f"  Segment: {seg}")
