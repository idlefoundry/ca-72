"""Fixed circuit modulation cloth and its brass ferrules.

Coordinates are screen drawing units. The matching main signal runs are cast iron.
"""

from math import hypot


def place(gland, elbow, material, brass_ink, type_on_face):
    paths = {
        "mix-oscillator": [(371,849),(407,861),(464,858),(506,845),(535,844)],
        "mix-feed": [(465,858),(480,842),(484,818)],
        "mix-filter": [(1836,551),(1856,547),(1875,544)],
        "filter-envelope": [(2057,651),(2055,618),(2056,551),(2058,512),(2041,490)],
        "amplifier-envelope": [(2424,324),(2446,318),(2452,302),(2447,287)],
    }
    for name, positions in paths.items():
        half = [(x/2,y/2) for x,y in positions]
        fitting = ((0, half[0]), (-1, half[-1])) if name != "mix-feed" else ((-1, half[-1]),)
        for index, (x, y) in fitting:
            gland(f"modulation fitting/{name}/{index}", x, y, 4)
        elbow("modulation cloth/" + name, half, 1.8, .0028, material)
        # Short opposed strands lie across the jacket where it is seen from above.
        for (x, y), (xx, yy) in zip(half,half[1:]):
            distance = hypot(xx-x, yy-y)
            dx,dy = (xx-x)/distance,(yy-y)/distance
            for i in range(3, round(distance), 3):
                xx,yy = x+dx*i,y+dy*i
                skew = 1.25 if i%2 else -1.25
                elbow("modulation cloth/stitch",
                      [(xx-dy*1.2-dx*skew, yy+dx*1.2-dy*skew),
                       (xx+dy*1.2+dx*skew, yy-dx*1.2+dy*skew)],
                      .17,.00445,brass_ink)
    for x,y in [(484,803),(1836,536)]:
        type_on_face("modulation feedthrough identifier","M",x/2,y/2,5.3,center=True)
