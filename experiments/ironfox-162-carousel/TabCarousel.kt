/* This Source Code Form is subject to the Mozilla Public License, v. 2.0. */
package org.mozilla.fenix.tabstray.ui.tabpage

import androidx.compose.animation.core.animateFloatAsState
import androidx.compose.foundation.gestures.detectVerticalDragGestures
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.pager.HorizontalPager
import androidx.compose.foundation.pager.rememberPagerState
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableFloatStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberUpdatedState
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.graphicsLayer
import androidx.compose.ui.input.pointer.pointerInput
import androidx.compose.ui.platform.LocalDensity
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.unit.dp
import mozilla.components.compose.draggable.ItemInteractionState
import org.mozilla.fenix.R
import org.mozilla.fenix.compose.rememberSwipeToDismissBoxState
import org.mozilla.fenix.tabstray.data.TabsTrayItem
import org.mozilla.fenix.tabstray.ui.tabitems.TabGridTabItem
import org.mozilla.fenix.tabstray.ui.tabitems.TabsTrayItemSelectionState
import org.mozilla.fenix.trackingprotection.TrackersBlockedCard

@Composable
internal fun TabCarousel(
    tabs: List<TabsTrayItem.Tab>,
    selectedIndex: Int,
    modifier: Modifier,
    onTabClose: (TabsTrayItem.Tab) -> Unit,
    onClick: (TabsTrayItem) -> Unit,
    onLongClick: (TabsTrayItem) -> Unit,
    showGrid: () -> Unit,
    trackersBlockedCount: Int?,
    onPrivacyReportTapped: (() -> Unit)?,
) {
    if (tabs.isEmpty()) return
    val pagerState = rememberPagerState(initialPage = selectedIndex.coerceIn(tabs.indices)) { tabs.size }
    val threshold = with(LocalDensity.current) { 90.dp.toPx() }
    val close by rememberUpdatedState(onTabClose)
    Column(modifier = modifier.fillMaxWidth()) {
        TextButton(onClick = showGrid, modifier = Modifier.align(Alignment.End)) {
            Text(stringResource(R.string.tab_view_grid))
        }
        if (trackersBlockedCount != null) {
            TrackersBlockedCard(
                trackersBlockedCount = trackersBlockedCount,
                modifier = Modifier.align(Alignment.CenterHorizontally).padding(horizontal = 16.dp),
                onPrivacyReportTapped = onPrivacyReportTapped,
            )
        }
        HorizontalPager(
            state = pagerState,
            contentPadding = PaddingValues(horizontal = 42.dp, vertical = 16.dp),
            pageSpacing = 12.dp,
            key = { tabs[it].id },
        ) { index ->
            val tab = tabs[index]
            val latestTab by rememberUpdatedState(tab)
            var verticalOffset by remember(tab.id) { mutableFloatStateOf(0f) }
            val offset by animateFloatAsState(verticalOffset, label = "tab-dismiss")
            val scale by animateFloatAsState(
                if (pagerState.currentPage == index) 1f else 0.9f,
                label = "tab-page",
            )
            TabGridTabItem(
                tab = tab,
                modifier = Modifier.graphicsLayer {
                    translationY = offset
                    scaleX = scale
                    scaleY = scale
                }.pointerInput(tab.id, threshold) {
                    var drag = 0f
                    detectVerticalDragGestures(
                        onDragStart = { drag = 0f },
                        onDragCancel = { verticalOffset = 0f },
                        onDragEnd = {
                            verticalOffset = 0f
                            if (drag <= -threshold) close(latestTab)
                        },
                    ) { change, amount ->
                        change.consume()
                        drag += amount
                        verticalOffset = drag.coerceIn(-threshold * 2, 0f)
                    }
                },
                swipeToDismissBoxState = rememberSwipeToDismissBoxState(id = tab.id),
                swipingEnabled = false,
                interactionState = ItemInteractionState(),
                onCloseClick = onTabClose,
                onClick = onClick,
                onLongClick = onLongClick,
                selectionState = TabsTrayItemSelectionState(
                    multiSelectEnabled = false,
                    isSelected = false,
                    isFocused = pagerState.currentPage == index,
                    focusEnabled = true,
                ),
            )
        }
    }
}
