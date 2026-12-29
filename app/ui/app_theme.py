"""Paleta y estilos compartidos por la aplicación y el ingreso."""
from tkinter import ttk
from app.ui.platform_support import UI_FONT
from app.ui.text_navigation import install_word_navigation
from app.ui.checkbox_style import install_checkbox_style


def apply_theme(root):
    install_word_navigation(root)
    style = ttk.Style(root)
    style.theme_use('clam')
    root.configure(background='#edf2f6')
    style.configure('.', font=(UI_FONT, 10), background='#ffffff', foreground='#243449')
    style.configure('TFrame', background='#ffffff')
    style.configure('TLabel', background='#ffffff')
    style.configure('Title.TLabel', font=(UI_FONT, 19, 'bold'), foreground='#17394b')
    style.configure('Muted.TLabel', foreground='#647789')
    style.configure('Eyebrow.TLabel', font=(UI_FONT, 9, 'bold'), foreground='#147d8b')
    style.configure('Sidebar.TFrame', background='#132d40')
    style.configure('Sidebar.TLabel', background='#132d40', foreground='#d7e5ed')
    style.configure('SidebarTitle.TLabel', background='#132d40', foreground='#ffffff',
                    font=(UI_FONT, 23, 'bold'))
    style.configure('SidebarMuted.TLabel', background='#132d40', foreground='#a9bfce',
                    font=(UI_FONT, 9))
    style.configure('SidebarHeading.TLabel', background='#132d40', foreground='#78d3cc',
                    font=(UI_FONT, 9, 'bold'))
    style.configure('Preview.TFrame', background='#edf2f6')
    style.configure('Preview.TLabel', background='#edf2f6', foreground='#647789')
    style.configure('PreviewTitle.TLabel', background='#edf2f6', foreground='#17394b',
                    font=(UI_FONT, 16, 'bold'))
    style.configure('Section.TLabel', font=(UI_FONT, 11, 'bold'), foreground='#126b78',
                    background='#edf7f6', padding=(12, 10))
    style.configure('TEntry', fieldbackground='#f8fafc', padding=8, bordercolor='#d8e2ea',
                    lightcolor='#d8e2ea', darkcolor='#d8e2ea', borderwidth=1)
    style.map('TEntry', bordercolor=[('focus', '#168b96')])
    style.configure('TCombobox', padding=7, fieldbackground='#f8fafc', bordercolor='#d8e2ea',
                    lightcolor='#d8e2ea', darkcolor='#d8e2ea', arrowsize=14)
    style.configure('TButton', padding=(12, 9), background='#edf2f6', borderwidth=0,
                    foreground='#29475a', focusthickness=2, focuscolor='#147d8b')
    style.map('TButton', background=[('disabled', '#f1f4f7'), ('pressed', '#cadbe4'), ('active', '#dde8ef')],
              foreground=[('disabled', '#8898a6')])
    style.configure('Primary.TButton', background='#147d8b', foreground='white', font=(UI_FONT, 10, 'bold'))
    style.map('Primary.TButton', background=[('disabled', '#afbdc9'), ('pressed', '#0c5260'), ('active', '#106675')],
              foreground=[('disabled', '#f3f6fb')])
    style.configure('Sidebar.TButton', background='#24465b', foreground='#edf6fa',
                    focuscolor='#78d3cc', anchor='w')
    style.map('Sidebar.TButton', background=[('pressed', '#315e74'), ('active', '#30566c')],
              foreground=[('disabled', '#91a7b5')])
    install_checkbox_style(root, style)
    style.configure('TCheckbutton', background='#ffffff')
    style.map('TCheckbutton', background=[('disabled', '#ffffff'), ('active', '#edf7f6')])
    style.configure('Sidebar.TCheckbutton', background='#132d40', foreground='#d7e5ed', padding=(0, 5))
    style.map('Sidebar.TCheckbutton', background=[('active', '#24465b'), ('!active', '#132d40')],
              foreground=[('disabled', '#91a7b5')])
    style.configure('TSeparator', background='#e1e9ef')
    style.configure('TPanedwindow', background='#dce5ec')
    style.configure('TNotebook', background='#ffffff', borderwidth=0, tabmargins=(0, 6, 0, 0))
    style.configure('TNotebook.Tab', padding=(14, 9), background='#edf2f6')
    style.map('TNotebook.Tab', background=[('selected', '#147d8b'), ('active', '#dde8ef')],
              foreground=[('selected', '#ffffff')])
    style.configure('TScrollbar', background='#becfdf', troughcolor='#e8eef5', borderwidth=0)
    style.layout('Choice.TRadiobutton', [('Button.border', {'sticky': 'nswe', 'children': [
        ('Radiobutton.padding', {'children': [
            ('Radiobutton.label', {'sticky': 'nswe'})], 'sticky': 'nswe'})]})])
    style.configure('Choice.TRadiobutton', padding=(10, 7), background='#e3ebf5', anchor='center',
                    borderwidth=3, relief='solid')
    # Reservar el borde evita que el botón cambie de tamaño al recibir el foco.
    choice_border = [('focus', '#153e65'), ('selected', '#147d8b'),
                     ('active', '#cbdced'), ('!focus', '#e3ebf5')]
    style.map('Choice.TRadiobutton', background=[('selected', '#147d8b'), ('active', '#cbdced')],
              foreground=[('selected', 'white')], bordercolor=choice_border,
              lightcolor=choice_border, darkcolor=choice_border)
