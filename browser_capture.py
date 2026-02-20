"""
Browser Client-Area Capture Module
Detects the active browser window and captures only the webpage content area,
excluding browser chrome (tabs, address bar, bookmarks, borders).
Uses Win32 API for window detection and client area extraction.
"""

import ctypes
import ctypes.wintypes
import mss
from PIL import Image

# Win32 API constants
SUPPORTED_BROWSERS = [
    "chrome", "firefox", "edge", "brave", "opera", "vivaldi", "arc"
]

# Win32 structs and functions
user32 = ctypes.windll.user32
dwmapi = ctypes.windll.dwmapi

class RECT(ctypes.Structure):
    _fields_ = [
        ("left", ctypes.c_long),
        ("top", ctypes.c_long),
        ("right", ctypes.c_long),
        ("bottom", ctypes.c_long),
    ]


def get_foreground_window():
    """Returns the HWND of the currently active foreground window."""
    return user32.GetForegroundWindow()


def get_window_title(hwnd):
    """Returns the title text of a window."""
    length = user32.GetWindowTextLengthW(hwnd)
    if length == 0:
        return ""
    buf = ctypes.create_unicode_buffer(length + 1)
    user32.GetWindowTextW(hwnd, buf, length + 1)
    return buf.value


def get_window_class(hwnd):
    """Returns the window class name."""
    buf = ctypes.create_unicode_buffer(256)
    user32.GetClassNameW(hwnd, buf, 256)
    return buf.value


def is_browser_window(hwnd):
    """Check if the given window handle belongs to a known browser."""
    title = get_window_title(hwnd).lower()
    class_name = get_window_class(hwnd).lower()
    
    for browser in SUPPORTED_BROWSERS:
        if browser in title or browser in class_name:
            return True
    return False


def find_browser_window():
    """
    Finds a browser window. Strategy:
    1. Check if the foreground window is a browser
    2. If not, enumerate all windows to find one
    Returns HWND or None.
    """
    # First, check the foreground window
    fg_hwnd = get_foreground_window()
    if fg_hwnd and is_browser_window(fg_hwnd):
        return fg_hwnd
    
    # Enumerate visible windows to find a browser
    found = []
    
    def enum_callback(hwnd, _):
        if user32.IsWindowVisible(hwnd):
            if is_browser_window(hwnd):
                found.append(hwnd)
        return True
    
    WNDENUMPROC = ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_int, ctypes.POINTER(ctypes.c_int))
    user32.EnumWindows(WNDENUMPROC(enum_callback), 0)
    
    return found[0] if found else None


def get_client_area_bbox(hwnd):
    """
    Gets the client area (webpage content) bounding box in screen coordinates.
    Uses GetClientRect + ClientToScreen to get precise content area,
    excluding title bar, tabs, address bar, bookmarks bar, and window borders.
    
    Returns dict {'top': y, 'left': x, 'width': w, 'height': h} for mss,
    or None on failure.
    """
    # Get client area dimensions (relative to window)
    client_rect = RECT()
    if not user32.GetClientRect(hwnd, ctypes.byref(client_rect)):
        return None
    
    # Convert top-left corner to screen coordinates
    point_top_left = ctypes.wintypes.POINT(client_rect.left, client_rect.top)
    user32.ClientToScreen(hwnd, ctypes.byref(point_top_left))
    
    # Convert bottom-right corner to screen coordinates
    point_bottom_right = ctypes.wintypes.POINT(client_rect.right, client_rect.bottom)
    user32.ClientToScreen(hwnd, ctypes.byref(point_bottom_right))
    
    width = point_bottom_right.x - point_top_left.x
    height = point_bottom_right.y - point_top_left.y
    
    if width <= 0 or height <= 0:
        return None
    
    return {
        'top': point_top_left.y,
        'left': point_top_left.x,
        'width': width,
        'height': height
    }


def capture_browser_content():
    """
    High-level function: detect browser → get client area → capture → return PIL Image.
    
    Returns:
        PIL.Image on success, None if no browser found or capture failed.
    """
    hwnd = find_browser_window()
    if not hwnd:
        return None
    
    # Bring the browser to front if it's not already
    title = get_window_title(hwnd)
    print(f"Found browser: {title}")
    
    bbox = get_client_area_bbox(hwnd)
    if not bbox:
        print("Failed to get client area coordinates.")
        return None
    
    print(f"Client area: {bbox}")
    
    # Capture using mss
    with mss.mss() as sct:
        sct_img = sct.grab(bbox)
        img = Image.frombytes("RGB", sct_img.size, sct_img.bgra, "raw", "BGRX")
        return img
