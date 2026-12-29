"""Motion inside an SVG, for the few moments where it tells something: saved, a chart that arrives, progress that advances.

Power Apps has no animation property. An Image control draws an SVG from a data URI, and the browser runs the CSS written
inside that SVG. What is documented, what the community showed and what nobody confirmed is in references/motion.md; the
rules that come from it are built in here:

    CSS only        @keyframes in a <style> of the drawing. No script, no hover, no external file: an image runs none of them
    the truth       a still drawing with the final shape is always under the moving one. Where the motion does not run (the
                    Power Apps app on some iPhones, reduced motion, an export) the picture is complete and right
    restart         a browser shares one clock between equal images, so a second "saved" would appear already finished.
                    replay, a formula that changes each time, goes into the names of the animation and starts it again
    reduced motion  @media (prefers-reduced-motion: reduce) stops everything, and on=, a true or false formula of the app,
                    writes no animation at all

Loading is not here: use the native Spinner of the library, which moves by itself in every player.
"""
MOTION = "appMovimiento"        # the named formula of an app that turns every animation on or off
EASE = "cubic-bezier(.2,.8,.2,1)"


def name(base, replay=None):
    """The name of an animation inside a Power Fx text, with the token that starts it again."""
    return f'{base}" & {replay} & "' if replay else base


def style(rules, on=MOTION):
    """The <style> of a drawing as a piece of a Power Fx text: nothing when the app turned the motion off."""
    css = (f"<style>{rules}@media (prefers-reduced-motion:reduce){{*{{animation:none!important}}}}</style>")
    return f'" & If({on}, "{css}", "") & "'


def picture(body, w, h):
    """The formula, without '=', of an Image: body is SVG with single quotes and pieces of Power Fx joined with &."""
    return (f"\"data:image/svg+xml;utf8,\" & EncodeUrl(\"<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 {w} {h}' "
            f"width='{w}' height='{h}' fill='none'>{body}</svg>\")")


def check(color, replay, on=MOTION):
    """A circle with its tick, drawn once in under half a second, for something that was saved. color is a hex text formula or
    a literal #RRGGBB; replay changes with every event, such as the time of the notice."""
    ink = color if color.startswith("#") else f'" & {color} & "'
    ring, tick = name("ring", replay), name("tick", replay)
    line = f"stroke='{ink}' stroke-width='4' stroke-linecap='round' stroke-linejoin='round'"
    shapes = "<circle cx='24' cy='24' r='20'{}/><path d='M15 24.5l6 6 12-13'{}/>"
    moving = shapes.format(f" class='{ring}'", f" class='{tick}'")
    rules = (f".{ring}{{stroke-dasharray:126;animation:{ring} .32s {EASE} backwards}}"
             f".{tick}{{stroke-dasharray:28;animation:{tick} .22s .2s {EASE} backwards}}"
             f"@keyframes {ring}{{from{{stroke-dashoffset:126}}}}@keyframes {tick}{{from{{stroke-dashoffset:28}}}}")
    return picture(f"{style(rules, on)}<g {line} stroke-opacity='.35'>{shapes.format('', '')}</g><g {line}>{moving}</g>", 48, 48)


def bar(start, end, color, track, replay, w=320, h=8, on=MOTION):
    """A progress bar that goes from the figure it had to the new one. start and end are formulas of 0 to 1. The still bar
    has the final width, so the figure is right even where nothing moves."""
    grow = name("grow", replay)
    number = lambda value: f'" & Text(Max(0, Min(1, {value})) * {w}, "0.0", "en-US") & "'
    ratio = f'" & Text(If({end} > 0, Max(0, Min(1, {start} / {end})), 0), "0.000", "en-US") & "'
    paint = lambda value: value if value.startswith("#") else f'" & {value} & "'
    rules = (f".{grow}{{transform-origin:0 0;animation:{grow} .5s {EASE} backwards}}"
             f"@keyframes {grow}{{from{{transform:scaleX({ratio})}}}}")
    shape = lambda more: f"<rect width='{number(end)}' height='{h}' rx='{h / 2:g}' fill='{paint(color)}'{more}/>"
    return picture(f"{style(rules, on)}<rect width='{w}' height='{h}' rx='{h / 2:g}' fill='{paint(track)}'/>"
                   + shape(" fill-opacity='.35'") + shape(f" class='{grow}'"), w, h)


# ---------------------------------------------------------------- pieces for the charts, which build their own SVG

LINE, COLUMN = "traza", "sube"      # the classes that a chart gives to its line and to its columns


def chart_style(on):
    """The style of a chart that draws itself when it arrives: its line runs from left to right and its columns grow. Put
    LINE on a path with pathLength='1' and COLUMN on each rect, over a pale copy of the same shape."""
    return (f'If({on}, "<style>.{LINE}{{stroke-dasharray:1;animation:{LINE} .7s {EASE} backwards}}'
            f'.{COLUMN}{{transform-box:fill-box;transform-origin:50% 100%;animation:{COLUMN} .45s {EASE} backwards}}'
            f'@keyframes {LINE}{{from{{stroke-dashoffset:1}}}}@keyframes {COLUMN}{{from{{transform:scaleY(0)}}}}'
            '@media (prefers-reduced-motion:reduce){*{animation:none!important}}</style>", "")')
