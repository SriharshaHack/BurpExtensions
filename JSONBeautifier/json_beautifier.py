# -*- coding: utf-8 -*-
#
# JSON Beautifier - Burp Suite Extension
#
# Adds a "JSON Beautifier" tab to Burp's HTTP message editors (request & response).
# Features:
#   - Pretty-prints JSON with 4-space indentation
#   - Compact / minify toggle
#   - Unescape toggle (sticky across all tabs): recursively decodes escaped JSON
#   - Editable: modifications are written back into the HTTP message
#
# Requires: Jython standalone JAR configured in Burp Suite
#           Extender > Options > Python Environment
#

from burp import IBurpExtender
from burp import IMessageEditorTabFactory
from burp import IMessageEditorTab

from javax.swing import (
    JPanel, JCheckBox, JLabel, BorderFactory, Box, BoxLayout, JButton
)
from java.awt import BorderLayout, Font, Color, Cursor
from java.awt.event import ActionListener
from javax.swing.border import EmptyBorder

import json


def _to_bytes(text):
    """Convert a Python string to bytes for Burp's text editor."""
    if isinstance(text, unicode):
        return text.encode("utf-8")
    return text


# =========================================================================
# BurpExtender – main entry point
# =========================================================================
class BurpExtender(IBurpExtender, IMessageEditorTabFactory):
    """Registers the JSON Beautifier message editor tab factory."""

    # Shared sticky state for Unescape — survives across all tab instances
    _unescape_enabled = False

    def registerExtenderCallbacks(self, callbacks):
        self._callbacks = callbacks
        self._helpers = callbacks.getHelpers()

        callbacks.setExtensionName("JSON Beautifier")
        callbacks.registerMessageEditorTabFactory(self)
        callbacks.printOutput("JSON Beautifier extension loaded successfully.")

    def createNewInstance(self, controller, editable):
        return JSONBeautifierTab(self, controller, editable)


# =========================================================================
# JSONBeautifierTab – the custom message editor tab
# =========================================================================
class JSONBeautifierTab(IMessageEditorTab):
    """
    A tab that appears alongside Raw / Hex in Burp's HTTP message editors
    whenever the body contains JSON.

    Features:
      - Pretty-print / compact toggle
      - Sort keys toggle
      - Unescape toggle (sticky – shared across all editor tabs)
      - Editable with Burp's built-in search (Ctrl+F)
    """

    _TB_BG  = Color(0xF5, 0xF5, 0xF7)
    _BD_CLR = Color(0xDD, 0xDD, 0xDD)

    def __init__(self, extender, controller, editable):
        self._extender  = extender
        self._helpers   = extender._helpers
        self._callbacks = extender._callbacks
        self._editable  = editable

        # State
        self._currentMessage = None
        self._isRequest      = True
        self._parsedData     = None
        self._isCompact      = False

        self._buildUI()

    # ------------------------------------------------------------------
    # UI construction
    # ------------------------------------------------------------------
    def _buildUI(self):
        self._panel = JPanel(BorderLayout())

        # ---- Toolbar ----
        tb = JPanel()
        tb.setLayout(BoxLayout(tb, BoxLayout.X_AXIS))
        tb.setBackground(self._TB_BG)
        tb.setBorder(BorderFactory.createCompoundBorder(
            BorderFactory.createMatteBorder(0, 0, 1, 0, self._BD_CLR),
            EmptyBorder(5, 10, 5, 10)
        ))

        # Title
        lbl = JLabel(u"\u2728 JSON Beautifier")
        lbl.setFont(Font("SansSerif", Font.BOLD, 13))
        lbl.setForeground(Color(0x33, 0x33, 0x33))
        tb.add(lbl)
        tb.add(Box.createHorizontalGlue())

        # Compact / Beautify
        self._compactBtn = self._mkBtn("Compact", Font.PLAIN)
        self._compactBtn.setToolTipText(
            "Toggle between pretty-printed and compact JSON")
        self._compactBtn.addActionListener(_CompactListener(self))
        tb.add(self._compactBtn)
        tb.add(Box.createHorizontalStrut(10))

        # Unescape (initialise from shared sticky state)
        self._unescCb = self._mkCb("Unescape",
            "Recursively decode escaped JSON strings (sticky across tabs)")
        self._unescCb.setSelected(BurpExtender._unescape_enabled)
        self._unescCb.addActionListener(_UnescapeListener(self))
        tb.add(self._unescCb)

        self._panel.add(tb, BorderLayout.NORTH)

        # ---- Text editor (Burp's built-in – has Ctrl+F search) ----
        self._txtInput = self._callbacks.createTextEditor()
        self._txtInput.setEditable(self._editable)
        self._panel.add(self._txtInput.getComponent(), BorderLayout.CENTER)

    def _mkBtn(self, text, style):
        b = JButton(text)
        b.setFont(Font("SansSerif", style, 11))
        b.setFocusPainted(False)
        b.setCursor(Cursor.getPredefinedCursor(Cursor.HAND_CURSOR))
        return b

    def _mkCb(self, text, tip):
        c = JCheckBox(text)
        c.setFont(Font("SansSerif", Font.PLAIN, 11))
        c.setBackground(self._TB_BG)
        c.setFocusPainted(False)
        c.setCursor(Cursor.getPredefinedCursor(Cursor.HAND_CURSOR))
        c.setToolTipText(tip)
        return c

    # ------------------------------------------------------------------
    # IMessageEditorTab
    # ------------------------------------------------------------------
    def getTabCaption(self):
        return "JSON Beautifier"

    def getUiComponent(self):
        return self._panel

    def isEnabled(self, content, isRequest):
        if content is None:
            return False
        body = self._extractBody(content, isRequest)
        if not body or not body.strip():
            return False
        try:
            json.loads(body)
            return True
        except (ValueError, TypeError):
            return False

    def setMessage(self, content, isRequest):
        self._currentMessage = content
        self._isRequest      = isRequest

        if content is None:
            self._parsedData = None
            self._txtInput.setText(None)
            self._txtInput.setEditable(False)
            return

        body = self._extractBody(content, isRequest)
        if not body:
            self._parsedData = None
            self._txtInput.setText(None)
            self._txtInput.setEditable(False)
            return

        try:
            data = json.loads(body)
            if self._unescCb.isSelected():
                data = self._deepUnescape(data)
            self._parsedData = data
        except Exception:
            self._parsedData = None
            self._txtInput.setText(_to_bytes(body))
            self._txtInput.setEditable(self._editable)
            return

        self._renderText()
        self._txtInput.setEditable(self._editable)

    def getMessage(self):
        if not self.isModified():
            return self._currentMessage
        try:
            edited = self._txtInput.getText().tostring()
            data   = json.loads(edited)
            body   = json.dumps(data, ensure_ascii=False).encode("utf-8")
        except Exception:
            body = self._txtInput.getText()

        if self._isRequest:
            info = self._helpers.analyzeRequest(self._currentMessage)
        else:
            info = self._helpers.analyzeResponse(self._currentMessage)

        headers = list(info.getHeaders())
        headers = self._fixCL(headers, len(body))
        return self._helpers.buildHttpMessage(headers, body)

    def isModified(self):
        return self._txtInput.isTextModified()

    def getSelectedData(self):
        return self._txtInput.getSelectedText()

    # ------------------------------------------------------------------
    # Rendering
    # ------------------------------------------------------------------
    def _renderText(self):
        if self._parsedData is None:
            return
        if self._isCompact:
            t = json.dumps(self._parsedData,
                           ensure_ascii=False, separators=(',', ':'))
        else:
            t = json.dumps(self._parsedData, indent=4,
                           ensure_ascii=False)
        self._txtInput.setText(_to_bytes(t))

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------
    def _extractBody(self, content, isRequest):
        try:
            if isRequest:
                info = self._helpers.analyzeRequest(content)
            else:
                info = self._helpers.analyzeResponse(content)
            body = content[info.getBodyOffset():]
            return body.tostring() if hasattr(body, 'tostring') else str(body)
        except Exception:
            return None

    @staticmethod
    def _deepUnescape(data):
        """Recursively parse stringified JSON values."""
        if isinstance(data, basestring):
            try:
                parsed = json.loads(data)
                if isinstance(parsed, basestring) and parsed == data:
                    return data
                return JSONBeautifierTab._deepUnescape(parsed)
            except (ValueError, TypeError):
                return data
        elif isinstance(data, dict):
            return {k: JSONBeautifierTab._deepUnescape(v)
                    for k, v in data.items()}
        elif isinstance(data, list):
            return [JSONBeautifierTab._deepUnescape(i) for i in data]
        return data

    @staticmethod
    def _fixCL(headers, length):
        result, found = [], False
        for h in headers:
            if h.lower().startswith("content-length:"):
                result.append("Content-Length: %d" % length)
                found = True
            else:
                result.append(h)
        if not found:
            result.append("Content-Length: %d" % length)
        return result


# =========================================================================
# Listeners
# =========================================================================

class _CompactListener(ActionListener):
    def __init__(self, tab):
        self._tab = tab
    def actionPerformed(self, e):
        self._tab._isCompact = not self._tab._isCompact
        self._tab._compactBtn.setText(
            "Beautify" if self._tab._isCompact else "Compact")
        self._tab._renderText()


class _UnescapeListener(ActionListener):
    def __init__(self, tab):
        self._tab = tab
    def actionPerformed(self, e):
        # Persist the choice globally (sticky across all tabs)
        BurpExtender._unescape_enabled = self._tab._unescCb.isSelected()
        if self._tab._currentMessage is not None:
            self._tab.setMessage(
                self._tab._currentMessage, self._tab._isRequest)
