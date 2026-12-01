"""Who calls PartDesign::FeatureExtrude::buildExtrusion? Expand its callers.

From the app's console:   run('examples/expand_callers.py')
From the command line:    qt-graphkit-app --script examples/expand_callers.py
Names provided by the app: gk (the graph on screen), app_window.
"""

TARGET = "PartDesign::FeatureExtrude::buildExtrusion"

if app_window.source_name is None:  # noqa: F821 - provided by the app
    app_window.open_source("demo")  # noqa: F821
gk.show(TARGET)  # noqa: F821
exp = gk.expand(TARGET, direction="in", types={"CALLS"})  # noqa: F821
gk.select(TARGET)  # noqa: F821
callers = sorted(exp.added)
print(f"{TARGET} is called by {len(callers)}: {', '.join(callers)}")
