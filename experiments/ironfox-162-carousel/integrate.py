#!/usr/bin/env python3
"""Integrate the source prototype into a prepared IronFox 162.0 Gecko tree."""
from argparse import ArgumentParser
from pathlib import Path

TAB_PAGE = Path("mobile/android/fenix/app/src/main/java/org/mozilla/fenix/tabstray/ui/tabpage")
ANCHOR = ") {\n    if (displayTabsInGrid) {\n        TabGrid("
ENTRY = """) {
    var nativeGrid by remember { mutableStateOf(false) }
    if (!nativeGrid && displayTabsInGrid && selectionMode == TabsTrayState.Mode.Normal &&
        tabs.isNotEmpty() && tabs.all { it is TabsTrayItem.Tab } && header == null &&
        !displayTabGroupOnboarding
    ) {
        TabCarousel(
            tabs = tabs.filterIsInstance<TabsTrayItem.Tab>(),
            selectedIndex = selectedItemIndex,
            modifier = modifier,
            onTabClose = onTabClose,
            onClick = onItemClick,
            onLongClick = onItemLongClick,
            showGrid = { nativeGrid = true },
            trackersBlockedCount = trackersBlockedCount,
            onPrivacyReportTapped = onPrivacyReportTapped,
        )
        return
    }
    if (displayTabsInGrid) {
        TabGrid("""


def integrate(gecko: Path) -> None:
    directory = gecko / TAB_PAGE
    layout = directory / "TabLayout.kt"
    carousel = directory / "TabCarousel.kt"
    original = layout.read_text(encoding="utf-8")
    if carousel.exists() or "TabCarousel(" in original or original.count(ANCHOR) != 1:
        raise ValueError("Expected the unmodified IronFox 162.0 tab layout. No files updated.")
    source = Path(__file__).with_name("TabCarousel.kt").read_text(encoding="utf-8")
    with carousel.open("x", encoding="utf-8", newline="\n") as output:
        output.write(source)
    layout.write_text(original.replace(ANCHOR, ENTRY, 1), encoding="utf-8", newline="\n")


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("gecko", type=Path, help="Prepared IronFox 162.0 Gecko source directory")
    integrate(parser.parse_args().gecko)
