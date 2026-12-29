"""Pequeñas diferencias de presentación y eventos entre sistemas."""
import sys

UI_FONT = 'Segoe UI' if sys.platform == 'win32' else 'Sans'


def wheel_events(widget):
    if widget.tk.call('tk', 'windowingsystem') == 'x11':
        return ('<MouseWheel>', '<Button-4>', '<Button-5>')
    return ('<MouseWheel>',)


def reverse_tab_events(widget):
    # Tk de Windows con Python 3.8 rechaza ISO_Left_Tab al registrar el enlace.
    if widget.tk.call('tk', 'windowingsystem') == 'x11':
        return ('<Shift-Tab>', '<ISO_Left_Tab>')
    return ('<Shift-Tab>',)
