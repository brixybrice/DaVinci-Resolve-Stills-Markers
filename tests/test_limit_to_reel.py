# Self-check for "Limit to reel". Runs without Resolve:
#   python3 tests/test_limit_to_reel.py
import ast, os, re

SRC = os.path.join(os.path.dirname(__file__), "..", "Stills_Markers_python.py")
tree = ast.parse(open(SRC, encoding="utf-8").read())
NAMES = ("clip_reel", "collect_reel_ranges", "reel_at", "list_reels", "select_markers", "delete_timeline_marker")
funcs = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name in NAMES]
assert len(funcs) == len(NAMES)


class MPI:
    def __init__(self, **props): self.props = props
    def GetMetadata(self, key): return self.props.get(key.replace(" ", "_"), "")
    GetClipProperty = GetMetadata


class Item:
    def __init__(self, start, end, name, mpi): self.s, self.e, self.n, self.m = start, end, name, mpi
    def GetStart(self): return self.s
    def GetEnd(self): return self.e
    def GetName(self): return self.n
    def GetMediaPoolItem(self): return self.m


class Timeline:
    tracks = [
        [Item(1000, 1100, "A_1000C001.mxf", MPI(Reel_Number="A_1000_1CFQ")),
         Item(1100, 1200, "A_1001C001.mxf", MPI(Reel_Number="A_1001_1CFQ")),
         Item(1200, 1300, "A207C001_260504K9.mxf", MPI(Reel_Name="A207C001_260504K9")),
         Item(1300, 1400, "Interview.mov", MPI(Reel_Name="TAPE7")),
         Item(1400, 1500, "Title", None)],
        [Item(1150, 1160, "B_0001C001.mxf", MPI(Reel_Number="B_0001"))],   # covers part of A_1001
    ]
    def GetTrackCount(self, kind): return len(self.tracks)
    def GetItemListInTrack(self, kind, i): return self.tracks[i - 1]


ns = {"re": re, "timeline_start": 1000,
      "markers": {10: "tl10", 120: "tl120", 155: "tl155", 199: "tl199", 450: "title", 900: "gap"},
      "clip_markers": {120: "cl120", 210: "cl210"},
      "markers_in_out": {120: "tl120"}, "clip_markers_in_out": {120: "cl120"}}
exec(compile(ast.Module(body=funcs, type_ignores=[]), SRC, "exec"), ns)
ranges = ns["reel_ranges"] = ns["collect_reel_ranges"](Timeline())
select, at = ns["select_markers"], ns["reel_at"]

assert ns["list_reels"](ranges) == ["A_1000_1CFQ", "A_1001_1CFQ", "B_0001", "A207", "TAPE7"]
assert at(ranges, 1099) == "A_1000_1CFQ" and at(ranges, 1100) == "A_1001_1CFQ"   # the end frame is the next clip's
assert at(ranges, 1155) == "B_0001" and at(ranges, 1450) == "" and at(ranges, 1900) == ""

assert select("timeline", False, "") == ns["markers"]                              # no limit: as before
assert select("both", False, "") == {**ns["clip_markers"], **ns["markers"]}
assert list(select("timeline", False, "A_1001_1CFQ")) == [120, 199]                 # 155 shows B_0001
assert select("both", False, "A207") == {210: "cl210"}
assert select("both", True, "A_1001_1CFQ") == {120: "tl120"}                       # with In/Out, timeline wins
assert select("timeline", True, "A_1000_1CFQ") == {}

# One marker deleted at a time; False when Resolve has no such method
assert ns["delete_timeline_marker"](type("T", (), {"DeleteMarkerAtFrame": lambda self, f: f == 5})(), 5.0)
assert not ns["delete_timeline_marker"](type("T", (), {"DeleteMarkerAtFrame": None})(), 5)

# Renaming on a partial run: same color inside and outside the reel, only the inside ones change
rename = next(n for n in tree.body if isinstance(n, ast.If) and getattr(n.test, "id", "") == "_pending_marker_renames")


class MarkerTimeline:
    def __init__(self, can_delete_one, refuse=None):
        self.m = {10: self.info("old10"), 120: self.info("old120"), 130: self.info("other color", "Red")}
        self.wiped, self.refuse = [], refuse
        if not can_delete_one: self.DeleteMarkerAtFrame = None
    @staticmethod
    def info(name, color="Blue", note="n", dur=1, data="d"):
        return {"color": color, "name": name, "note": note, "duration": dur, "customData": data}
    def GetMarkers(self): return dict(self.m)
    def DeleteMarkerAtFrame(self, f): return self.m.pop(f, None) is not None
    def DeleteMarkersByColor(self, c):
        self.wiped.append(c); self.m = {f: i for f, i in self.m.items() if i["color"] != c}
    def AddMarker(self, f, color, name, note, dur, data):
        if name == self.refuse or f in self.m: return False
        self.m[f] = self.info(name, color, note, dur, data); return True


def run(tl, partial, frames):
    exec(compile(ast.Module(body=[rename], type_ignores=[]), SRC, "exec"), {
        **ns, "timeline": tl, "settings": {}, "change_page": lambda p: None, "partial_run": partial,
        "_processed_frames": set(frames),
        "_pending_marker_renames": [(f, "Blue", f"new{f}", "n", 1, "d") for f in frames]})
    return {f: i["name"] for f, i in sorted(tl.m.items())}


t = MarkerTimeline(True)
assert run(t, True, [120]) == {10: "old10", 120: "new120", 130: "other color"} and not t.wiped
assert run(MarkerTimeline(False), True, [120]) == {10: "old10", 120: "old120", 130: "other color"}           # left as is
assert run(MarkerTimeline(True, "new120"), True, [120]) == {10: "old10", 120: "old120", 130: "other color"}  # put back
assert run(MarkerTimeline(True), False, [10, 120]) == {10: "new10", 120: "new120", 130: "other color"}       # full run

print("ok")
