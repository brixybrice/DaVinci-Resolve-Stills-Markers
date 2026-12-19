# Runs the whole script, window included, against a fake Resolve:
#   python3 tests/test_full_run.py        (-v: show the script's own output)
# Covers the chosen colors and their sub folders, the reel limit and the metadata JSON files.
import builtins, contextlib, io, json, os, shutil, sys, tempfile, time
from collections import defaultdict
from PIL import Image

SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "Stills_Markers_python.py")
CODE = compile(open(SRC, encoding="utf-8").read(), SRC, "exec")
START = 86400  # 01:00:00:00 at 24 fps


def tc_to_frame(tc):
    h, m, s, f = map(int, tc.split(":"))
    return ((h * 60 + m) * 60 + s) * 24 + f


def frame_to_tc(n):
    return f"{n // 86400:02}:{n // 1440 % 60:02}:{n // 24 % 60:02}:{n % 24:02}"


# ── Fake Resolve ──────────────────────────────────────────────────────────────
class Clip:
    def __init__(self, name, start, dur, reel):
        self.name, self.start, self.dur = name, start, dur
        self.props = {"Reel Number": reel, "Clip Name": name, "Type": "Video", "Resolution": "64x36",
                      "Start TC": "10:00:00:00", "FPS": "24", "File Path": ""}
    def GetStart(self): return self.start
    def GetEnd(self): return self.start + self.dur
    def GetDuration(self): return self.dur
    def GetLeftOffset(self): return 0
    def GetName(self): return self.name
    def GetMarkers(self): return {}
    def GetMediaPoolItem(self): return self
    def GetMetadata(self, key=None): return self.props.get(key, "") if key else dict(self.props)
    GetClipProperty = GetMetadata


class Resolve:
    """Resolve, project, media pool, gallery, album and timeline in one object."""
    def __init__(self):
        self.clips = [Clip("A_0001C001.mxf", START, 100, "R1"), Clip("A_0002C001.mxf", START + 100, 100, "R2")]
        mk = lambda color: {"color": color, "name": "", "note": "", "duration": 1, "customData": ""}
        self.markers = {10: mk("Blue"), 20: mk("Red"), 110: mk("Blue"), 120: mk("Green")}
        self.tc, self.page, self.stills, self.labels = frame_to_tc(START + 105), "edit", [], {}
    # project / pages
    def GetProjectManager(self): return self
    def GetCurrentProject(self): return self
    def GetCurrentPage(self): return self.page
    def OpenPage(self, p): self.page = p; return True
    def GetGallery(self): return self
    def GetCurrentTimeline(self): return self
    def GetMediaPool(self): return self
    def GetRootFolder(self): return self
    def GetSubFolderList(self): return []
    def GetSubFolders(self): return {}
    def GetClipList(self): return [self]
    def GetClipProperty(self, key=None):
        p = {"Type": "Timeline", "In": "", "Out": "", "Start TC": frame_to_tc(START), "End TC": frame_to_tc(START + 199)}
        return p.get(key, "") if key else p
    # timeline
    def GetName(self): return "My TL"
    def GetStartFrame(self): return START
    def GetSetting(self, key): return {"timelineFrameRate": 24.0, "timelineDropFrameTimecode": "0"}.get(key, "64")
    def GetTrackCount(self, kind): return 1
    def GetItemListInTrack(self, kind, i): return self.clips
    def GetMarkers(self): return {k: dict(v) for k, v in self.markers.items()}
    def GetCurrentTimecode(self): return self.tc
    def SetCurrentTimecode(self, tc): self.tc = tc; return True
    def GetCurrentVideoItem(self):
        return next(c for c in self.clips if c.start <= tc_to_frame(self.tc) < c.GetEnd())
    # gallery
    def GetGalleryStillAlbums(self): return [self]
    def GetCurrentStillAlbum(self): return self
    def SetCurrentStillAlbum(self, a): return True
    def GetAlbumName(self, a): return "My TL"
    def GetStills(self): return self.stills
    def GrabStill(self): self.stills.append((len(self.stills), tc_to_frame(self.tc))); return self.stills[-1]
    def DeleteStills(self, s): self.stills = [x for x in self.stills if x not in s]; return True
    def SetLabel(self, s, l): self.labels[s] = l; return True
    def ExportStills(self, stills, folder, prefix, fmt):
        for n, frame in stills:
            stem = os.path.join(folder, f"still_{frame}")
            Image.new("RGB", (64, 36), (frame % 256, frame * 7 % 256, 90)).save(stem + "." + fmt)
            open(stem + ".drx", "w").close()


# ── Fake UI: the items are built from the script's own window ─────────────────
class Widget:
    def __init__(self, props):
        self.items, self.CurrentIndex, self.Text, self.Checked, self.Enabled = [], 0, "", False, True
        self.__dict__.update(props)
    def AddItem(self, t): self.items.append(t)
    def AddItems(self, ts): self.items += list(ts)
    def InsertSeparator(self, i): self.items.insert(i, "---")
    @property
    def CurrentText(self): return self.items[self.CurrentIndex] if self.items else ""
    @CurrentText.setter
    def CurrentText(self, t):
        if t in self.items: self.CurrentIndex = self.items.index(t)


class UI:
    """Each AddWindow takes the widgets built just before it. `steps`: one function per window shown."""
    def __init__(self, steps): self.built, self.steps, self.ids, self.heights, self.result = {}, list(steps), [], [], None
    def __getattr__(self, kind):
        def make(*args):
            for a in args:
                if isinstance(a, dict) and "ID" in a:
                    assert a["ID"] not in self.built, a["ID"]
                    self.built[a["ID"]] = Widget(a)
        return make
    def FindWindow(self, i): return self if i in self.ids else None
    def UIDispatcher(self, ui): return self
    def AddWindow(self, props, content):
        self.ids.append(props["ID"]); self.heights.append(props["FixedSize"][1])
        self.widgets, self.built, self.On = self.built, {}, defaultdict(lambda: Widget({}))
        return self
    def GetItems(self): return self.widgets
    def Show(self): pass
    Hide = Show
    def ExitLoop(self, result=None): self.result = result
    def RunLoop(self):
        self.steps.pop(0)(self)
        return self.result
    def click(self, button):
        assert self.widgets[button].Enabled, button
        self.On[button].Clicked({})


def run(resolve, out, color="Any", folder="", extra=(), reel=None, home=None, before_start=None, **checks):
    """One run of the script. extra = [(color, sub folder)] added with "+", checks = {checkbox ID: state}."""
    def first(ui):
        w = ui.widgets
        for box, on in {"ExportCheckBox": True, "CreateTimelineFolderCheckBox": False, "CreateSubFolderCheckBox": False,
                        "RestrictToInOutCheckBox": False, "ExportEdlMarkersCheckBox": True, "OpenDestCheckBox": False,
                        "RemoveDrxCheckBox": True, "BurninCheckBox": False, "OpenGateCropCheckBox": False, **checks}.items():
            w[box].Checked = on
        w["ExportToLineEdit"].Text = out
        w["MarkersComboBox"].CurrentText = color
        w["MarkerFolderLineEdit"].Text = folder
        if reel: w["ReelComboBox"].CurrentText = reel
        ui.On["MarkersComboBox"].CurrentIndexChanged({})

    def fill(n):  # the row just added
        def step(ui):
            ui.widgets[f"ExtraColorComboBox{n}"].CurrentText = extra[n][0]
            ui.On[f"ExtraColorComboBox{n}"].CurrentIndexChanged({})
            if extra[n][1] is not None: ui.widgets[f"ExtraFolderLineEdit{n}"].Text = extra[n][1]
        return step

    def window(n):
        def step(ui):
            first(ui) if n == 0 else fill(n - 1)(ui)
            if n == len(extra) and before_start: before_start(ui)
            ui.click("AddColorButton" if n < len(extra) else "StartButton")
        return step
    return launch(resolve, [window(n) for n in range(len(extra) + 1)], home)


def launch(resolve, steps, home=None):
    ui = UI(steps)
    ui.UIManager = ui
    own_home = home or tempfile.mkdtemp()
    argv, sleep, sys.argv, time.sleep = sys.argv, time.sleep, [os.path.join(own_home, "script.py")], lambda s: None
    log = io.StringIO()
    try:
        with contextlib.redirect_stdout(sys.stdout if "-v" in argv else log):
            exec(CODE, {"__name__": "__main__", "resolve": resolve, "fusion": ui, "bmd": ui, "exit": sys.exit})
    finally:
        sys.argv, time.sleep = argv, sleep
        if not home: shutil.rmtree(own_home, ignore_errors=True)
    assert "Could not" not in log.getvalue(), log.getvalue()
    assert not ui.steps and len(set(ui.ids)) == len(ui.ids)
    return ui


def tree(out):
    return sorted(os.path.relpath(os.path.join(r, f), out) for r, _, fs in os.walk(out) for f in fs)


def entries(folder):
    """{timeline offset: (color, still)} of the folder's JSON; every still must be on disk."""
    m = json.load(open(os.path.join(folder, ".My_TL_stills_metadata.json")))["markers_metadata"]
    for v in m.values(): assert os.path.isfile(os.path.join(folder, v["exported_filename"])), v["exported_filename"]
    return {int(k) - START: v["marker_color"] for k, v in m.items()}


HIDDEN = [".My_TL_clips.json", ".My_TL_stills_metadata.json"]
still = lambda n: f"still_{START + n}.jpg"
EDL = "My_TL_stillsMarkers.edl"
files = lambda **folders: sorted([EDL] + [os.path.join(d.replace("_", " ").strip(), f) for d, ns in folders.items()
                                          for f in HIDDEN + [still(n) for n in ns]])

if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        def new(name):
            path = os.path.join(tmp, name); os.mkdir(path); return path

        # Any color: everything in one folder, as before
        out = new("any")
        run(Resolve(), out)
        assert tree(out) == sorted(HIDDEN + [EDL] + [still(n) for n in (10, 20, 110, 120)]), tree(out)
        assert entries(out) == {10: "Blue", 20: "Red", 110: "Blue", 120: "Green"}

        # Two colors out of three, each in the folder typed by the user; one EDL, without Green
        out = new("two")
        r = Resolve()
        ui = run(r, out, "Blue", "Stills", [("Red", "Poster Frames")])
        assert tree(out) == files(Stills=(10, 110), Poster_Frames=(20,)), tree(out)
        assert entries(out + "/Stills") == {10: "Blue", 110: "Blue"} and entries(out + "/Poster Frames") == {20: "Red"}
        assert len(r.stills) == 3 and open(os.path.join(out, EDL)).read().count("|C:") == 3
        assert ui.heights == [567, 595]

        # First color again: only its folder is rewritten
        before = os.stat(out + "/Poster Frames/" + HIDDEN[1]).st_mtime_ns
        run(Resolve(), out, "Blue", "Stills", ReplaceStillsCheckBox=True)
        assert tree(out) == files(Stills=(10, 110), Poster_Frames=(20,))
        assert os.stat(out + "/Poster Frames/" + HIDDEN[1]).st_mtime_ns == before

        # Skip still grab: the stills already in the sub folders are found again
        run(Resolve(), out, "Blue", "Stills", [("Red", "Poster Frames")], SkipGrabCheckBox=True)
        assert tree(out) == files(Stills=(10, 110), Poster_Frames=(20,)) and entries(out + "/Stills") == {10: "Blue", 110: "Blue"}

        # Empty name = main folder; same folder for two colors, whatever the case; nothing outside the export folder
        out = new("mixed")
        run(Resolve(), out, "Blue", "", [("Red", "../QC"), ("Green", "qc")])
        assert tree(out) == sorted(HIDDEN + [EDL, still(10), still(110)] + ["QC/" + f for f in HIDDEN + [still(20), still(120)]]), tree(out)
        assert entries(out) == {10: "Blue", 110: "Blue"} and entries(out + "/QC") == {20: "Red", 120: "Green"}

        # The proposed row: next color with markers, named after it; the name follows the color until it is typed
        def proposed(ui):
            w = ui.widgets
            assert (w["ExtraColorComboBox0"].CurrentText, w["ExtraFolderLineEdit0"].Text) == ("Green", "Green")
        run(Resolve(), new("proposed"), "Blue", "", [("Green", None)], before_start=proposed)

        # Same color twice: Start is blocked
        def twice(ui):
            w = ui.widgets
            w["ExtraColorComboBox0"].CurrentText = "Blue"; ui.On["ExtraColorComboBox0"].CurrentIndexChanged({})
            assert not w["StartButton"].Enabled and "twice" in w["InfoLabel"].Text
            w["ExtraColorComboBox0"].CurrentText = "Red"; ui.On["ExtraColorComboBox0"].CurrentIndexChanged({})
            assert w["StartButton"].Enabled and w["InfoLabel"].Text.startswith("3 stills")
            counts = lambda: [w[c + "Count"].Text for c in ("MarkersComboBox", "ExtraColorComboBox0")]
            assert counts() == ["2 stills", "1 still"]
            w["ReelComboBox"].CurrentText = "R2"; ui.On["ReelComboBox"].CurrentIndexChanged({})
            assert counts() == ["1 still", "0 stills"]      # the counts follow the reel
            w["ReelComboBox"].CurrentText = "All reels"; w["MarkersComboBox"].CurrentText = "Any"
            ui.On["MarkersComboBox"].CurrentIndexChanged({})
            assert counts() == ["4 stills", ""]
        run(Resolve(), new("twice"), "Blue", "", [("Red", "QC")], before_start=twice)

        # Remembered at the next run; "−" removes the right row and keeps every other setting; "Any" ignores the rows
        home, out = new("home"), new("saved")
        run(Resolve(), out, "Blue", "A", [("Red", "B"), ("Green", "C")], home=home)
        out2 = new("saved2")
        def remove_red(ui):
            assert ui.widgets["ExtraFolderLineEdit1"].Text == "C"
            ui.widgets["ExportToLineEdit"].Text = out2
            ui.widgets["ReelComboBox"].CurrentText = "R2"
            ui.click("RemoveColorButton0")
        def start(ui):
            w = ui.widgets
            assert "ExtraColorComboBox1" not in w and w["ReelComboBox"].CurrentText == "R2"
            assert (w["ExtraColorComboBox0"].CurrentText, w["ExtraFolderLineEdit0"].Text) == ("Green", "C")
            ui.click("StartButton")
        launch(Resolve(), [remove_red, start], home)
        assert tree(out2) == files(A=(110,), C=(120,)), tree(out2)
        out3 = new("saved3")
        run(Resolve(), out3, "Any", "A", home=home)
        assert len(tree(out3)) == 7 and entries(out3)

        # One reel after the other in the same folders: the first one stays in the JSON
        out, two = new("reels"), ("Blue", "S", [("Red", "QC")])
        ui = run(Resolve(), out, *two, reel="R1")
        assert ui.widgets["ReelComboBox"].items == ["All reels", "Current: R2", "R1", "R2"]
        assert entries(out + "/S") == {10: "Blue"}
        run(Resolve(), out, *two, reel="Current: R2")
        assert entries(out + "/S") == {10: "Blue", 110: "Blue"} and entries(out + "/QC") == {20: "Red"}
        out = new("reels1")
        run(Resolve(), out, reel="R1"); run(Resolve(), out, reel="R2")
        assert entries(out) == {10: "Blue", 20: "Red", 110: "Blue", 120: "Green"}

        # Sub folder + separator + timeline name, then the color folders inside it; the separator is remembered
        home, out = new("home2"), new("sep")
        boxes = dict(home=home, CreateSubFolderCheckBox=True, SubFolderTimelineCheckBox=True)
        for sep, name in ((None, "Stills_My_TL"), (" - ", "Stills - My_TL"), ("", "StillsMy_TL")):
            def type_sep(ui):
                field = ui.widgets["SubFolderSeparatorLineEdit"]
                assert field.Enabled and (sep is not None or field.Text == "_")
                if sep is not None: field.Text = sep
            run(Resolve(), out, "Red", "QC", before_start=type_sep, **boxes)
            assert entries(os.path.join(out, name, "QC")) == {20: "Red"}
            def remembered(ui): assert ui.widgets["SubFolderSeparatorLineEdit"].Text == ("_" if sep is None else sep)
            run(Resolve(), new("again" + name), "Red", before_start=remembered, home=home)

        # One color then another in the main folder: both stay in the JSON
        out = new("then")
        run(Resolve(), out, "Blue"); run(Resolve(), out, "Red")
        assert entries(out) == {10: "Blue", 20: "Red", 110: "Blue"}
    print("ok")
