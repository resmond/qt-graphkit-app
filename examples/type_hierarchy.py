"""Walk PartDesign::Pad up its type hierarchy (DERIVES_FROM) to the root and print the chain.

From the app's console:   run('examples/type_hierarchy.py')
From the command line:    qt-graphkit-app --script examples/type_hierarchy.py
"""

START = "PartDesign::Pad"

if app_window.source_name is None:  # noqa: F821 - provided by the app
    app_window.open_source("demo")  # noqa: F821
gk.show(START)  # noqa: F821
chain, current = [START], START
while True:
    gk.expand(current, direction="out", types={"DERIVES_FROM"})  # noqa: F821
    parents = gk.neighbours(current, "out", {"DERIVES_FROM"})  # noqa: F821
    if not parents:
        break
    current = parents[0]
    chain.append(current)
gk.layout()  # noqa: F821
print(" -> ".join(chain))
