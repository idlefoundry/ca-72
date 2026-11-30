"""Replay full-opacity and feathered route footprints at both proof widths."""

from pathlib import Path

from PIL import Image, ImageChops, ImageDraw


class Clearance:
    def __init__(self, out: Path, entries, size, panel_width):
        self.out = out
        self.size = size
        self.scale = size[0] / panel_width
        self.report = []
        self.dial_ink = Image.new("L", size)
        with Image.open(out / "native-art/panel-dials.png") as frame:
            height = round(925 * self.scale)
            self.dial_ink.paste(frame.getchannel("A").resize((size[0], height), Image.Resampling.LANCZOS))
        shapes = Image.new("L", size)
        draw = ImageDraw.Draw(shapes)
        # Include furniture borders and the entire boundary between the two bays.
        for rect in [(0,0,36,1775), (3072,0,3108,1775), (0,0,3108,130),
                     (0,925,3108,1041), (0,1759,3108,1775)]:
            draw.rectangle(self.box(rect), fill=255)
        for entry in entries:
            if entry["surface"] in {"upper","keys","rail","wheels","standalone","window"}:
                draw.rectangle(self.box(entry["hit"]), fill=255)
        self.blockers = {}
        for variant in ("standalone","hosted"):
            with Image.open(out / f"{variant}-obstacles.png") as frame:
                self.blockers[variant] = ImageChops.lighter(
                    ImageChops.lighter(frame.getchannel("A"), self.dial_ink), shapes
                )
        with Image.open(out / "mixer-seat-mask.png") as frame:
            self.verify("mixer ON seats × native dial ink", frame.getchannel("A"), self.dial_ink)

    def box(self, rect):
        return tuple(round(v * self.scale) for v in rect)

    @staticmethod
    def collision(a, b):
        # Both sides are binarized independently. Even an alpha value of 1 is protected.
        return ImageChops.multiply(a.point(lambda v: 255 if v else 0),
                                   b.point(lambda v: 255 if v else 0)).getbbox()

    def verify(self, name, mask, protected):
        assert mask.size == protected.size
        w,h = mask.size
        default = (1380,round(h * 1380/w))
        for width in (w,1380):
            if width == 1380:
                active = mask.resize(default, Image.Resampling.LANCZOS)
                shields = protected.resize(default, Image.Resampling.LANCZOS)
            else:
                active, shields = mask, protected
            collision = self.collision(active, shields)
            assert collision is None, (name,width,collision)
            border = active.getbbox()
            assert border is None or (0 < border[0] < border[2] < active.width and
                                      0 < border[1] < border[3] < active.height), (name,width,border)
            self.report.append((name,width,border or "hidden",0))

    def check(self, name, mask, hosted=False, foreground=()):
        variant = "hosted" if hosted else "standalone"
        protected = self.blockers[variant].crop((0,0,*mask.size))
        if foreground:
            draw = ImageDraw.Draw(protected)
            for rect in foreground:
                draw.rectangle(self.box(rect),fill=255)
        self.verify(name,mask,protected)

    def finish(self):
        with (self.out/"checks/clearance.tsv").open("w") as stream:
            print("surface\twidth_px\troute_alpha_bounds\toverlap_px",file=stream)
            for row in self.report:
                print(*row,sep="\t",file=stream)
