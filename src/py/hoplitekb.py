# -*- coding: utf-8 -*-
#
#  hoplitekb.py
#  HopliteKB-LibreOffice
#
#  Created by Jeremy March on 12/06/18.
#  Copyright (c) 2018-2022 Jeremy March. All rights reserved.
#
# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at http://mozilla.org/MPL/2.0/.
#

# toggle button modeled after: https://forum.openoffice.org/en/forum/viewtopic.php?p=200474#p200474

# put these two modules in subdirectory called pythonpath
# pythonpath is added to sys.path by LibreOffice uno
import sys
import traceback

import hoplite_accent
import options_dialog
import uno
import unohelper
from com.sun.star.awt import XKeyHandler
from com.sun.star.frame import (FeatureStateEvent, XDispatch,
                                XDispatchProvider, XFrameActionListener)
from com.sun.star.frame.FrameAction import COMPONENT_DETACHING
from com.sun.star.lang import XInitialization, XServiceInfo

ImplementationName = "com.philolog.hoplitekb.ProtocolHandler"
ServiceName = "com.sun.star.frame.ProtocolHandler"
Protocol = "com.philolog.hoplitekb:"
TogglePath = "open"


def log_exception():
    """Print the current exception to stderr (visible when LibreOffice is started from a terminal)."""
    traceback.print_exc(file=sys.stderr)


def get_text_range(controller):
    """Get the selected range of text in the LibreOffice document.

    If no text is currently selected, this will be the cursor position.
    Returns None if the selection is not a single range of text.
    """

    xIndexAccess = controller.getSelection()

    # the selection can also be a shape, frame, image or table cells. Shapes in particular must not
    # be treated as text: setString() on a shape replaces all of its text.
    if not hasattr(xIndexAccess, "supportsService") or not xIndexAccess.supportsService("com.sun.star.text.TextRanges"):
        return None

    count = xIndexAccess.getCount()

    # don't handle multiple selections
    if (count != 1):
        return None

    return xIndexAccess.getByIndex(0)  # allow ranges with length greater than zero: will replace whole range with character


def is_position_protected(position):
    """Is this position in a protected section, table cell or frame?"""

    # for nested sections only the innermost counts, which is how LibreOffice itself treats typing
    section = getattr(position, "TextSection", None)
    if section is not None and section.IsProtected:
        return True
    cell = getattr(position, "Cell", None)
    if cell is not None and cell.IsProtected:
        return True
    frame = getattr(position, "TextFrame", None)
    return frame is not None and frame.ContentProtected


def is_editable(controller, textrange):
    """May the user edit this range of text?

    LibreOffice does not enforce read-only documents or protected text when changes are made through
    its API, so we have to check for ourselves.
    """

    if controller.getModel().isReadonly():
        return False
    if is_position_protected(textrange.getStart()) or is_position_protected(textrange.getEnd()):
        return False
    if len(textrange.getString()) > 0:
        # there may also be protected text between the two ends
        paragraphs = textrange.createEnumeration()
        while paragraphs.hasMoreElements():
            paragraph = paragraphs.nextElement()  # or a table
            if is_position_protected(paragraph):
                return False
            if paragraph.supportsService("com.sun.star.text.TextTable"):
                if any(paragraph.getCellByName(name).IsProtected for name in paragraph.getCellNames()):
                    return False
    return True


def insert_string(controller, string):
    """Insert a string at the selected text range, replacing any selected text.

    Returns True if it was inserted, else False.
    """

    try:
        textrange = get_text_range(controller)
        if textrange is None or string is None or not is_editable(controller, textrange):
            return False
        textrange.setString(string)
        return True
    except Exception:
        log_exception()
        return False


# set default
unicode_mode = hoplite_accent.UnicodeMode.PRECOMPOSED
diacritics_keys = []


def set_diacritic_keys(val):
    """Set which keys correspond to which diacritics."""
    global diacritics_keys
    diacritics_keys = val


def set_unicode_mode(mode):
    """Set the unicode mode."""
    global unicode_mode
    unicode_mode = mode


transliterate_letters = {
  "a": "α",
  "b": "β",
  "g": "γ",
  "d": "δ",
  "e": "ε",
  "z": "ζ",
  "h": "η",
  "u": "θ",
  "i": "ι",
  "k": "κ",
  "l": "λ",
  "m": "μ",
  "n": "ν",
  "j": "ξ",
  "o": "ο",
  "p": "π",
  "r": "ρ",
  "s": "σ",
  "w": "ς",
  "t": "τ",
  "y": "υ",
  "f": "φ",
  "x": "χ",
  "c": "ψ",
  "v": "ω",
  "A": "Α",
  "B": "Β",
  "G": "Γ",
  "D": "Δ",
  "E": "Ε",
  "Z": "Ζ",
  "H": "Η",
  "U": "Θ",
  "I": "Ι",
  "K": "Κ",
  "L": "Λ",
  "M": "Μ",
  "N": "Ν",
  "J": "Ξ",
  "O": "Ο",
  "P": "Π",
  "R": "Ρ",
  "S": "Σ",
  "T": "Τ",
  "Y": "Υ",
  "F": "Φ",
  "X": "Χ",
  "C": "Ψ",
  "V": "Ω",
  "?": ";",
  ";": "·"
}


def transliterate(s):
    """Transliterate Roman letters and punctuation to Greek using the transliterate_letters dictionary."""
    return transliterate_letters.get(s)


class KeyHandler(unohelper.Base, XKeyHandler):
    """Handle LibreOffice key presses for one frame."""

    def __init__(self, frame_state):
        self.frame_state = frame_state

    def keyPressed(self, oEvent):
        """Transliterates letters or toggles diacritics.

        Returns True if the keypress is handled, else return False to pass it on to default handler.

        """

        # do not interfere with modified keys except shift
        # 1 shift                SHIFT
        # 2 control/command      MOD1
        # 4 alt                  MOD2
        # 8 control on macOS     MOD3
        if oEvent.Modifiers != 0 and oEvent.Modifiers != 1:
            return False

        controller = self.frame_state.controller
        if controller is None:
            return False

        letter = oEvent.KeyChar.value
        if letter in diacritics_keys:
            # if the diacritic can't be applied to the character before the cursor,
            # return False so LibreOffice types the key (e.g. a digit) normally
            return toggle_diacritic(controller, letter)

        a = transliterate(letter)
        if a is not None:
            # if it can't be inserted here, return False so LibreOffice handles the key normally
            return insert_string(controller, a)
        return False

    def keyReleased(self, oEvent):
        return False

    def disposing(self, source):
        pass


class FrameState(unohelper.Base, XFrameActionListener):
    """Keyboard on/off state for one frame (document window).

    LibreOffice creates a protocol handler per frame and may create more than one per frame,
    so the state is kept here, shared by every handler for the same frame, rather than on the handler.
    """

    def __init__(self, frame):
        self.frame = frame
        self.enabled = False
        self.controller = None  # controller the key handler is attached to, while enabled
        self.key_handler = KeyHandler(self)
        self.listeners = []  # list of (XStatusListener, URL)
        frame.addFrameActionListener(self)

    def set_enabled(self, enabled):
        if enabled == self.enabled:
            return
        if enabled:
            controller = self.frame.getController()
            if controller is None:
                return
            controller.addKeyHandler(self.key_handler)
            self.controller = controller
        else:
            self._detach_key_handler()
        self.enabled = enabled
        self.notify_all()

    def _detach_key_handler(self):
        if self.controller is not None:
            try:
                self.controller.removeKeyHandler(self.key_handler)
            except Exception:
                pass  # controller may already be disposed
            self.controller = None

    def add_listener(self, listener, url):
        self.listeners.append((listener, url))
        self.notify(listener, url)  # send the current state immediately

    def remove_listener(self, listener, url):
        self.listeners = [(lsn, u) for (lsn, u) in self.listeners if not (lsn == listener and u.Complete == url.Complete)]

    def notify(self, listener, url):
        if url.Path != TogglePath:
            return
        ev = FeatureStateEvent()
        ev.Source = self.frame
        ev.FeatureURL = url
        ev.IsEnabled = True
        ev.Requery = False
        ev.State = self.enabled
        try:
            listener.statusChanged(ev)
        except Exception:
            # listener is probably gone (e.g. toolbar destroyed): stop notifying it
            self.listeners = [(lsn, u) for (lsn, u) in self.listeners if lsn != listener]

    def notify_all(self):
        for listener, url in list(self.listeners):
            self.notify(listener, url)

    # XFrameActionListener
    def frameAction(self, ev):
        # the document is being detached from the frame (closing or reloading): turn the keyboard off
        if ev.Action == COMPONENT_DETACHING:
            self.set_enabled(False)

    # XEventListener
    def disposing(self, source):
        self._detach_key_handler()
        self.enabled = False
        self.listeners = []
        remove_frame_state(self)


_frame_states = []


def get_frame_state(frame):
    """Return the shared FrameState for the frame, creating it if needed."""
    for fs in _frame_states:
        if fs.frame == frame:
            return fs
    fs = FrameState(frame)
    _frame_states.append(fs)
    return fs


def remove_frame_state(frame_state):
    if frame_state in _frame_states:
        _frame_states.remove(frame_state)


def toggle_diacritic(controller, args):
    """Handle diacritic key press.

    Returns True if the character before the cursor was changed, else False.
    """
    try:
        if args is None or len(args) < 1:
            return False

        if args == diacritics_keys[0]:  # "1": #"rough":
            diacritic_to_add = hoplite_accent.Diacritic.ROUGH_BREATHING
        elif args == diacritics_keys[1]:  # "2": #"smooth":
            diacritic_to_add = hoplite_accent.Diacritic.SMOOTH_BREATHING
        elif args == diacritics_keys[2]:  # "3": #"acute":
            diacritic_to_add = hoplite_accent.Diacritic.ACUTE
        elif args == diacritics_keys[3]:  # "4": #"grave":
            diacritic_to_add = hoplite_accent.Diacritic.GRAVE
        elif args == diacritics_keys[4]:  # "5": #"circumflex":
            diacritic_to_add = hoplite_accent.Diacritic.CIRCUMFLEX
        elif args == diacritics_keys[5]:  # "6": #"macron":
            diacritic_to_add = hoplite_accent.Diacritic.MACRON
        elif args == diacritics_keys[6]:  # "7": #"breve":
            diacritic_to_add = hoplite_accent.Diacritic.BREVE
        elif args == diacritics_keys[7]:  # "8": #"iotasub":
            diacritic_to_add = hoplite_accent.Diacritic.IOTA_SUBSCRIPT
        elif args == diacritics_keys[8]:  # "9": #"diaeresis":
            diacritic_to_add = hoplite_accent.Diacritic.DIAERESIS
        else:
            return False

        xTextRange = get_text_range(controller)
        if xTextRange is None:
            return False
        xText = xTextRange.getText()
        xWordCursor = xText.createTextCursorByRange(xTextRange)
        xWordCursor.collapseToEnd()

        # go right to be sure the cursor we don't miss any combining chars, in case cursor is between a diacritic and the letter; max 6
        n = 0
        for i in range(0, 6):
            xWordCursor.goRight(1, True)
            s = xWordCursor.getString()
            if s is not None and len(s) > 0 and s[-1] not in hoplite_accent.combining_diacritics:
                xWordCursor.collapseToStart()  # roll back one
                break
            n = n + 1
            xWordCursor.collapseToEnd()  # go one by one

        # leave right fixed and go left until no more combining chars
        for j in range(0, 6 + n):
            xWordCursor.goLeft(1, True)
            s = xWordCursor.getString()
            if s is not None and len(s) > 0 and s[0] not in hoplite_accent.combining_diacritics:  # when != "a" this puts us one further past the comb. chars.
                break

        # get letter with any following combining chars, we decide what to do inside accent_letter
        letter_to_accent = xWordCursor.getString()
        if letter_to_accent is not None and len(letter_to_accent) > 0:
            new_letter = hoplite_accent.accent_letter(letter_to_accent, diacritic_to_add, unicode_mode, True)
            if new_letter is not None and is_editable(controller, xWordCursor):
                xWordCursor.setString(new_letter)
                return True
        return False

    except Exception:
        log_exception()
        return False


class ToolbarHandler(unohelper.Base, XServiceInfo, XInitialization,
                     XDispatchProvider, XDispatch):
    """Protocol handler for com.philolog.hoplitekb: URLs.

    LibreOffice creates this per frame and passes the frame via XInitialization.initialize().
    """

    def __init__(self, ctx, *args):
        self.ctx = ctx
        self.frame = None
        ensure_settings_loaded(ctx)
        if args:
            self.initialize(args)

    # XInitialization
    def initialize(self, args):
        for arg in args:
            if arg is not None and hasattr(arg, "getController"):  # the XFrame
                self.frame = arg
                break

    def _frame_state(self):
        if self.frame is None:
            return None
        return get_frame_state(self.frame)

    # XDispatchProvider
    def queryDispatch(self, url, name, flag):
        # only claim the commands we implement, so LibreOffice disables any others
        if url.Protocol == Protocol and url.Path == TogglePath:
            return self
        return None

    def queryDispatches(self, requests):
        return [self.queryDispatch(r.FeatureURL, r.FrameName, r.SearchFlags) for r in requests]

    # XDispatch
    def dispatch(self, url, args):
        if url.Protocol != Protocol or url.Path != TogglePath:
            return
        fs = self._frame_state()
        if fs is None:
            return
        try:
            fs.set_enabled(not fs.enabled)
        except Exception:
            log_exception()

    def addStatusListener(self, listener, url):
        fs = self._frame_state()
        if fs is not None and listener is not None:
            fs.add_listener(listener, url)

    def removeStatusListener(self, listener, url):
        fs = self._frame_state()
        if fs is not None:
            fs.remove_listener(listener, url)

    # XServiceInfo
    def getImplementationName(self):
        return ImplementationName

    def supportsService(self, name):
        return name == ServiceName

    def getSupportedServiceNames(self):
        return (ServiceName,)


# uno implementation
g_ImplementationHelper = unohelper.ImplementationHelper()

g_ImplementationHelper.addImplementation(
    ToolbarHandler,
    ImplementationName,
    (ServiceName,),)


# Settings
SETTINGS_NODE = options_dialog.SETTINGS_NODE
_settings_loaded = False


def ensure_settings_loaded(ctx=None):
    """Load settings the first time they are needed, rather than when the module is imported.

    An error here must not prevent the component from being created, so fall back to defaults.
    """
    global _settings_loaded
    if _settings_loaded:
        return
    _settings_loaded = True
    try:
        initialize_options_once(ctx)
    except Exception:
        log_exception()
    try:
        load_diacritic_keys(ctx)
    except Exception:
        log_exception()
        set_diacritic_keys(list(options_dialog.DEFAULT_DIACRITIC_KEYS))


def initialize_options_once(ctx=None):
    """Set initial unicode mode."""

    ctx = ctx or uno.getComponentContext()
    smgr = ctx.getServiceManager()
    readConfig, writeConfig = options_dialog.createConfigAccessor(ctx, smgr, SETTINGS_NODE)
    # UnicodeMode2 replaced UnicodeMode so that existing users were reset once to Precomposed
    umode = readConfig("UnicodeMode2")
    if umode == "PrecomposedPUA":
        set_unicode_mode(hoplite_accent.UnicodeMode.PRECOMPOSED_WITH_PUA)  # 1
    elif umode == "CombiningOnly":
        set_unicode_mode(hoplite_accent.UnicodeMode.COMBINING_ONLY)  # 2
    else:
        set_unicode_mode(hoplite_accent.UnicodeMode.PRECOMPOSED)  # 0


def load_diacritic_keys(ctx=None):
    """Set diacritic key mapping. Also called by the options dialog after the user changes it."""

    ctx = ctx or uno.getComponentContext()
    smgr = ctx.getServiceManager()
    readConfig, writeConfig = options_dialog.createConfigAccessor(ctx, smgr, SETTINGS_NODE)
    values = readConfig(*options_dialog.KEY_NAMES)
    set_diacritic_keys([value or default for value, default in zip(values, options_dialog.DEFAULT_DIACRITIC_KEYS)])


IMPLE_NAME = "com.philolog.hoplitekb.OptionsDialog"
SERVICE_NAME = "com.philolog.hoplitekb.OptionsDialog"


# set_unicode_mode() and load_diacritic_keys() are passed into options_dialog.py here
def create(ctx, *args):
    """Create option dialog to set unicode mode and diacritic key mapping."""
    ensure_settings_loaded(ctx)
    return options_dialog.create(ctx, *args, imple_name=IMPLE_NAME, service_name=SERVICE_NAME, on_options_changed=set_unicode_mode, reload_diacritics_keys=load_diacritic_keys)


g_ImplementationHelper.addImplementation(create, IMPLE_NAME, (SERVICE_NAME,),)
