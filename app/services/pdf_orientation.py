"""Orientación de impresión del recetario TARV, sin reducir su contenido."""


def portrait_tarv(document):
    """Gira solo las hojas apaisadas; las verticales se conservan."""
    for page in document:
        if page.rect.width > page.rect.height:
            page.set_rotation((page.rotation + 90) % 360)
