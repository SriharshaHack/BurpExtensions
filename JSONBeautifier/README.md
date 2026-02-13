# JSON Beautifier — Burp Suite Extension

A lightweight Burp Suite extension that adds a **JSON Beautifier** tab to every HTTP message editor (requests & responses), right alongside the built-in Raw and Hex tabs.

## Features

| Feature | Description |
|---|---|
| **Pretty-print** | 4-space indented JSON, auto-detected from the body |
| **Compact / Minify** | One-click toggle between pretty and compact JSON |
| **Unescape** | Recursively decode escaped/stringified JSON — sticky across all tabs |
| **Editable** | Modify the beautified JSON directly — changes are written back into the HTTP message |
| **Auto-detection** | Tab only appears when the body contains valid JSON |
| **Works everywhere** | Proxy, Repeater, Intruder, Logger, and any tool with a message editor |

## Requirements

| Requirement | Details |
|---|---|
| Burp Suite | Community or Professional (any recent version) |
| Jython | Standalone JAR ([download](https://www.jython.org/download)) |

## Installation

### 1. Configure Jython in Burp Suite

1. Download the **Jython Standalone JAR** from [jython.org/download](https://www.jython.org/download)
2. In Burp Suite, go to **Extender → Options**
3. Under **Python Environment**, click **Select file…** and choose the Jython JAR
4. Burp will confirm the Jython version

### 2. Load the Extension

1. Go to **Extender → Extensions → Add**
2. Set **Extension type** to **Python**
3. Click **Select file…** and choose `json_beautifier.py`
4. Click **Next** — the Output tab should show:
   ```
   JSON Beautifier extension loaded successfully.
   ```

## Usage

1. Browse / proxy traffic as usual
2. Select any request or response with a JSON body
3. Click the **JSON Beautifier** tab (next to Raw, Hex)
4. JSON is automatically pretty-printed with 4-space indentation
5. Use the toolbar controls:
   - **Compact** — switch to minified single-line JSON; click **Beautify** to switch back
   - **Unescape** — recursively decode escaped JSON strings (this choice persists across all editor tabs)
6. Edit the JSON directly — changes propagate back when the request is sent
7. Use **Ctrl+F** for Burp's built-in text search

### Unescape Example

Some APIs return JSON where values are themselves escaped JSON strings:

```json
{
    "data": "{\"user\":{\"name\":\"Alice\",\"id\":42}}"
}
```

With **Unescape** enabled, the extension recursively parses those strings:

```json
{
    "data": {
        "user": {
            "name": "Alice",
            "id": 42
        }
    }
}
```

## Troubleshooting

| Problem | Solution |
|---|---|
| Tab doesn't appear | The body isn't valid JSON. Check Content-Type or body format. |
| Extension fails to load | Ensure the Jython standalone JAR is configured in Extender → Options → Python Environment. |
| Unicode errors | The extension uses UTF-8 encoding. Ensure the response body is valid UTF-8. |
| Errors in Extender output | Check the **Errors** tab in Extender → Extensions for stack traces. |

## License

MIT — free for personal and commercial use.
