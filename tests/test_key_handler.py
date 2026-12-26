# Tests for the key handler in src/py/hoplitekb.py.
# LibreOffice is not available in CI, so uno is replaced by stubs and documents by small fakes.
import sys
import types
from pathlib import Path
from types import SimpleNamespace

import pytest


@pytest.fixture
def hk(monkeypatch):
    """Import hoplitekb with stubs in place of the uno modules."""

    def stub(name, **attrs):
        module = types.ModuleType(name)
        module.__dict__.update(attrs)
        monkeypatch.setitem(sys.modules, name, module)

    def interface(name):
        return type(name, (), {})

    class ImplementationHelper:
        def addImplementation(self, *args):
            pass

    for package in ("com", "com.sun", "com.sun.star"):
        stub(package)
    stub("uno")
    stub("unohelper", Base=type("Base", (), {}), ImplementationHelper=ImplementationHelper)
    stub("com.sun.star.awt", XKeyHandler=interface("XKeyHandler"), XContainerWindowEventHandler=interface("XContainerWindowEventHandler"))
    stub("com.sun.star.beans", PropertyValue=SimpleNamespace)
    stub("com.sun.star.frame", FeatureStateEvent=SimpleNamespace, XDispatch=interface("XDispatch"), XDispatchProvider=interface("XDispatchProvider"), XFrameActionListener=interface("XFrameActionListener"))
    stub("com.sun.star.frame.FrameAction", COMPONENT_DETACHING=0)
    stub("com.sun.star.lang", XInitialization=interface("XInitialization"), XServiceInfo=interface("XServiceInfo"))

    monkeypatch.syspath_prepend(str(Path(__file__).parent.parent / "src" / "py"))
    for name in ("hoplitekb", "options_dialog"):
        monkeypatch.delitem(sys.modules, name, raising=False)
    import hoplitekb

    hoplitekb.set_diacritic_keys(list("123456789"))

    def fail_on_exception():
        raise  # the extension logs exceptions and carries on, but in tests they are failures

    monkeypatch.setattr(hoplitekb, "log_exception", fail_on_exception)
    yield hoplitekb
    for name in ("hoplitekb", "options_dialog"):
        sys.modules.pop(name, None)


class FakeDoc:
    """A document holding one string; protection is given as properties for each position."""

    def __init__(self, text, readonly=False, protected=None):
        self.text = text
        self.readonly = readonly
        self.protected = protected or {}  # position: properties such as TextSection

    def isReadonly(self):
        return self.readonly


class FakeRange:
    """Stands in for both a text range and a text cursor."""

    def __init__(self, doc, start, end):
        self.doc, self.start, self.end = doc, start, end
        self.TextSection = self.Cell = self.TextFrame = None
        if start == end:
            self.__dict__.update(doc.protected.get(start, {}))

    def getStart(self):
        return FakeRange(self.doc, self.start, self.start)

    def getEnd(self):
        return FakeRange(self.doc, self.end, self.end)

    def getText(self):
        return self

    def createTextCursorByRange(self, textrange):
        return FakeRange(self.doc, textrange.start, textrange.end)

    def createEnumeration(self):
        positions = [FakeRange(self.doc, i, i) for i in range(self.start, self.end + 1)]
        return SimpleNamespace(hasMoreElements=lambda: len(positions) > 0, nextElement=lambda: positions.pop(0))

    def supportsService(self, name):
        return False

    def getString(self):
        return self.doc.text[self.start:self.end]

    def setString(self, string):
        self.doc.text = self.doc.text[:self.start] + string + self.doc.text[self.end:]
        self.end = self.start + len(string)

    def collapseToStart(self):
        self.end = self.start

    def collapseToEnd(self):
        self.start = self.end

    def goRight(self, count, expand):
        self.end = min(self.end + count, len(self.doc.text))

    def goLeft(self, count, expand):
        self.start = max(self.start - count, 0)


class FakeSelection:
    def __init__(self, items, service="com.sun.star.text.TextRanges"):
        self.items, self.service = items, service

    def supportsService(self, name):
        return name == self.service

    def getCount(self):
        return len(self.items)

    def getByIndex(self, index):
        return self.items[index]


def press(hk, doc, selection, key):
    controller = SimpleNamespace(getSelection=lambda: selection, getModel=lambda: doc)
    handler = hk.KeyHandler(SimpleNamespace(controller=controller))
    return handler.keyPressed(SimpleNamespace(Modifiers=0, KeyChar=SimpleNamespace(value=key)))


def press_at(hk, doc, key, start, end=None):
    return press(hk, doc, FakeSelection([FakeRange(doc, start, start if end is None else end)]), key)


def test_typing_and_diacritics(hk):
    doc = FakeDoc("λο")
    assert press_at(hk, doc, "g", 2) is True
    assert doc.text == "λογ"
    assert press_at(hk, doc, "3", 2) is True
    assert doc.text == "λόγ"
    assert press_at(hk, doc, "a", 0, 2) is True  # replaces the selected text
    assert doc.text == "αγ"
    assert press_at(hk, doc, "3", 2) is False  # not a vowel: LibreOffice types the digit


@pytest.mark.parametrize("key", ["a", "3"])
def test_selection_which_is_not_text(hk, key):
    doc = FakeDoc("α")
    # a selected shape: it has setString(), which would replace all of its text
    shape = FakeRange(doc, 0, 1)
    assert press(hk, doc, FakeSelection([shape], "com.sun.star.drawing.Shapes"), key) is False
    # a selected frame or table cells: not a collection at all
    assert press(hk, doc, SimpleNamespace(supportsService=lambda name: False), key) is False
    # nothing selected
    assert press(hk, doc, None, key) is False
    # more than one selection
    assert press(hk, doc, FakeSelection([FakeRange(doc, 1, 1), FakeRange(doc, 1, 1)]), key) is False
    assert doc.text == "α"


@pytest.mark.parametrize("key", ["a", "3"])
def test_read_only_document(hk, key):
    doc = FakeDoc("α", readonly=True)
    assert press_at(hk, doc, key, 1) is False
    assert doc.text == "α"


@pytest.mark.parametrize("key", ["a", "3"])
@pytest.mark.parametrize("name, flag", [("TextSection", "IsProtected"), ("Cell", "IsProtected"), ("TextFrame", "ContentProtected")])
def test_protected_text(hk, key, name, flag):
    doc = FakeDoc("α", protected={1: {name: SimpleNamespace(**{flag: True})}})
    assert press_at(hk, doc, key, 1) is False
    assert doc.text == "α"

    # a section, cell or frame which is not protected can be edited
    doc = FakeDoc("α", protected={1: {name: SimpleNamespace(**{flag: False})}})
    assert press_at(hk, doc, key, 1) is True
    assert doc.text != "α"


@pytest.mark.parametrize("position", [0, 2, 4])
def test_selection_including_protected_text(hk, position):
    # protected text at the start, middle or end of the selection
    doc = FakeDoc("αβγδ", protected={position: {"TextSection": SimpleNamespace(IsProtected=True)}})
    assert press_at(hk, doc, "a", 0, 4) is False
    assert doc.text == "αβγδ"
