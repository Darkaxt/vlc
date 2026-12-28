/*****************************************************************************
 * Copyright (C) 2024 VLC authors and VideoLAN
 *
 * This program is free software; you can redistribute it and/or modify
 * it under the terms of the GNU General Public License as published by
 * the Free Software Foundation; either version 2 of the License, or
 * ( at your option ) any later version.
 *
 * This program is distributed in the hope that it will be useful,
 * but WITHOUT ANY WARRANTY; without even the implied warranty of
 * MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE. See the
 * GNU General Public License for more details.
 *
 * You should have received a copy of the GNU General Public License
 * along with this program; if not, write to the Free Software
 * Foundation, Inc., 51 Franklin Street, Fifth Floor, Boston MA 02110-1301, USA.
 *****************************************************************************/
import QtQuick
import QtQuick.Layouts
import QtQml.Models
import QtQuick.Window
import QtQuick.Templates as T

import VLC.MainInterface
import VLC.Style
import VLC.Widgets as Widgets
import VLC.Playlist
import VLC.Player
import VLC.PlayerControls
import VLC.Dialogs
import VLC.Util

FocusScope {
    id: rootPlayer

    // Properties

    //behave like a Page
    property var pagePrefix: []

    readonly property int positionSliderY: controlBar.y + controlBar.sliderY

    // An absent video surface does not imply audio playback (for example,
    // Customize Player can open this view without loading any media).
    readonly property bool audioOnly: Player.isStarted
                                      && Player.audioTracks.count > 0
                                      && Player.videoTracks.count === 0

    readonly property string coverSource: {
        if (!MainCtx.audioCoverArt && !Player.hasVideoOutput) return VLCStyle.noArtAlbumCover
        if (Player.artwork &&
            Player.artwork.toString())
            return Player.artwork
        else if (Player.hasVideoOutput)
            return VLCStyle.noArtVideoCover
        else
            return VLCStyle.noArtAlbumCover
    }

    // Only applicable in video mode:
    property bool displayFadeRectangles: false
    property real implicitFadeRectangleHeight: VLCStyle.dp(206, VLCStyle.scale)

    // Private

    property bool _controlsUnderVideo: (MainCtx.pinVideoControls
                                        &&
                                        (MainCtx.intfMainWindow.visibility !== Window.FullScreen))

    property bool _keyPressed: false

    // Settings

    Accessible.role: Accessible.Client
    Accessible.name: qsTr("Player")
    AccessibleCompat.id: "playerView"

    // Events

    Binding {
        target: MainCtx
        property: "preferHotkeys"
        value: !libraryBrowser.activeFocus && !PlayerCustomization.editing && !PlayerCustomization.profilesVisible && !PlayerCustomization.onboardingVisible
        restoreMode: Binding.RestoreNone
    }
    Component.onDestruction: {
        MainCtx.preferHotkeys = false
        Player.setSubtitleClearance(0)
    }

    Keys.priority: Keys.AfterItem
    Keys.onPressed: (event) => {
        if(PlayerCustomization.editing){if(event.key===Qt.Key_Escape)PlayerCustomization.cancel();event.accepted=true;return}
        if (event.accepted)
            return

        _keyPressed = true

        rootPlayer.Navigation.defaultKeyAction(event)

        //unhandled keys are forwarded as hotkeys
        if (!event.accepted || !controlBar.visible)
            MainCtx.sendHotkey(event.key, event.modifiers);
    }

    Keys.onReleased: (event) => {
        if (event.accepted || _keyPressed === false)
            return

        _keyPressed = false

        rootPlayer.Navigation.defaultKeyReleaseAction(event)
    }

    // Private

    function _onNavigationCancel() {
        if (MainCtx.hasEmbededVideo && !MainCtx.canShowVideoPIP) {
            MainPlaylistController.stop()
        }

        History.previous()
    }

    //we draw both the view and the window here
    Theme.palette: VLCStyle.palette

    Theme.colorSet: Theme.Window

    property bool _keyboardNavigation: false
    property bool libraryVisible: false
    property url libraryFolder: ""
    property string layoutLibrarySection:""
    property int layoutQueueTab:0
    function layoutAction(key,invoker){
        switch(key){
        case "browser":layoutLibrarySection="";topBar.browseRequested();break
        case "folder":topBar.browseFolderRequested();break
        case "home":case "playlists":
            layoutLibrarySection=key;libraryFolder="";libraryVisible=true
            if(libraryBrowser.item)libraryBrowser.item.navigate(key)
            break
        case "bookmarks":case "chapters":
            layoutQueueTab=key==="chapters"?2:1
            if(playlistpopup.item)playlistpopup.item.positionTab=layoutQueueTab
            if(!playlistVisibility.isPlaylistVisible)controlBar.toggleQueue()
            break
        case "sidebar":controlBar.toggleQueue();break
        case "pip":MainCtx.playerView=false;break
        }
    }
    readonly property bool _surfaceHovered: playerSpecializationLoader.item?.pointerHovered ?? pointer.hovered
    readonly property point _surfacePointer: playerSpecializationLoader.item?.pointerPosition ?? pointer.point.position

    function _focusWithin(item) {
        for (let current = MainCtx.intfMainWindow.activeFocusItem; current; current = current.parent) {
            if (current === item) return true
        }
        return false
    }

    PlayerChromeState {
        id: chrome
        hidden: MainCtx.minimalView
        autoHideMode: MainCtx.controlsVisibility
        hideDelay: MainCtx.mouseHideTimeout
        fullscreenControls: MainCtx.showFullscreenControls
        mouseSensitivity: MainCtx.fullscreenControlsSensitivity
        fullscreen: MainCtx.intfMainWindow.visibility === Window.FullScreen
        topHovered: topBar.hovered || (rootPlayer._surfaceHovered && rootPlayer._surfacePointer.y <= topBar.height)
        bottomHovered: controlBar.hovered || (rootPlayer._surfaceHovered && rootPlayer._surfacePointer.y >= rootPlayer.height - controlBar.height)
        topFocused: rootPlayer._keyboardNavigation && rootPlayer._focusWithin(topBar)
        bottomFocused: rootPlayer._keyboardNavigation && !rootPlayer._focusWithin(topBar)
        topMenuOpen: rootPlayer.libraryVisible || topBar.menuOpen || (MainCtx.playerMenuOpen && !controlBar.menuOpen)
        bottomMenuOpen: rootPlayer.libraryVisible || controlBar.menuOpen || playlistVisibility.isPlaylistVisible
                        || Player.canRestorePlayback || (MainCtx.playerMenuOpen && !topBar.menuOpen)
        onHiddenChanged: {
            if (hidden) {
                rootPlayer.libraryVisible = false
                topBar.forceUnlock()
                controlBar.forceUnlock()
                MainCtx.closePlayerMenus()
                rootPlayer._keyboardNavigation = false
                rootPlayer.forceActiveFocus(Qt.OtherFocusReason)
            }
        }
    }
    HoverHandler { id: pointer; onPointChanged: chrome.pointerMoved(point.position) }
    Connections {
        target:PlayerCustomization
        function onEditingChanged(){if(PlayerCustomization.editing)MainCtx.minimalView=false}
    }
    TapHandler {
        acceptedButtons: Qt.AllButtons
        gesturePolicy: TapHandler.DragThreshold
        onPressedChanged: if (pressed) rootPlayer._keyboardNavigation = false
    }
    Shortcut {
        sequences: MainCtx.interfaceShortcutSequences("Ctrl+Shift+H")
        enabled: rootPlayer.visible && !PlayerCustomization.editing && !PlayerCustomization.profilesVisible && !PlayerCustomization.onboardingVisible
        onActivated: MainCtx.minimalView=!MainCtx.minimalView
    }

    PlayerPlaylistVisibilityFSM {
        id: playlistVisibility

    }

    Connections {
        target: MainCtx

        //playlist
        function onHasEmbededVideoChanged() {
            playlistVisibility.updateVideoEmbed()
        }
        function onAskShow() {
            MainCtx.minimalView=!MainCtx.minimalView
        }
    }

    Connections {
        target: MainCtx.playqueuePanel

        //playlist
        function onDockedChanged() {
            playlistVisibility.updatePlaylistDocked()
        }
        function onVisibleChanged() {
            playlistVisibility.updatePlaylistVisible()
        }
    }

    Loader {
        id: playerSpecializationLoader

        objectName: "playerSpecializationLoader"

        anchors {
            left: libraryBrowser.active ? libraryBrowser.right : parent.left
            right: parent.right
            top: (MainCtx.hasEmbededVideo && rootPlayer._controlsUnderVideo) ? topBar.bottom : parent.top
            bottom: (MainCtx.hasEmbededVideo && rootPlayer._controlsUnderVideo) ? controlBar.top : parent.bottom
        }

        sourceComponent: Player.isStarted && MainCtx.hasEmbededVideo ? videoComponent
                         : rootPlayer.audioOnly ? audioComponent : idleComponent

        property int cursorShape

        // Have padding here, so that the content (unlike background) does not go behind the top bar or the control bar:
        property real topPadding: (anchors.top === parent.top) ? topBar.height : 0
        property real bottomPadding: (anchors.bottom === parent.bottom) ? controlBar.height : 0

        component TouchDragHandler : DragHandler {
            id: touchDragHandler

            acceptedDevices: PointerDevice.TouchScreen

            minimumPointCount: 1
            maximumPointCount: 1

            target: null

            dragThreshold: VLCStyle.margin_normal

            property vector2d lastActiveTranslation

            // TODO: Use `createComponent()` and load directly from module instead, since
            //       it is pointless to keep the `QQmlComponent` around for this object.
            readonly property Component wheelToVLCConverterComponent: Component { WheelToVLCConverter { } }

            property WheelToVLCConverter wheelToVLCConverter

            // We synthesize wheel event with pixel delta. It is a to-do to handle
            // touch properly with precision adjustment, like on Android:
            onActiveTranslationChanged: {
                if (active) {
                    console.assert(wheelToVLCConverter)

                    const delta = Qt.point(activeTranslation.x - lastActiveTranslation.x,
                                           activeTranslation.y - lastActiveTranslation.y)

                    // WheelToVLCConverter can not handle sole pixel delta now, so we also
                    // use angle delta. This is similar to wheel events on some platforms:
                    wheelToVLCConverter.customWheelEvent(delta,
                                                         delta,
                                                         Qt.NoButton,
                                                         Qt.NoModifier,
                                                         true)

                    lastActiveTranslation = activeTranslation
                }
            }

            onActiveChanged: {
                if (active) {
                    if (!wheelToVLCConverter) {
                        wheelToVLCConverter = wheelToVLCConverterComponent.createObject(touchDragHandler)
                        wheelToVLCConverter.vlcWheelKey.connect(MainCtx, MainCtx.sendVLCHotkey)
                    }
                } else {
                    lastActiveTranslation = Qt.vector2d(0, 0)
                }
            }
        }

        Component {
            id: idleComponent

            Rectangle {
                objectName: "playerIdleView"
                color: "black"

                Image {
                    objectName: "playerIdleCone"
                    anchors.centerIn: parent
                    width: Math.min(PlayerStyle.px(128), parent.width / 2, parent.height / 2)
                    height: width
                    source: Player.playbackEngine === "mpv" ? PlayerStyle.mpvIcon(width, Screen.devicePixelRatio) : PlayerStyle.themedIcon("qrc:/redesign/icons/app.svg")
                    sourceSize: Player.playbackEngine === "mpv"
                        ? Qt.size(Math.ceil(width * Screen.devicePixelRatio), Math.ceil(height * Screen.devicePixelRatio))
                        : Qt.size(width, height)
                    fillMode: Image.PreserveAspectFit
                    smooth: false
                    visible: MainCtx.bgCone
                }
            }
        }

        Component {
            id: videoComponent

            FocusScope {
                // Video

                focus: true
                // VideoSurface accepts legacy hover events. Track on that
                // item before acceptance, rather than relying on an ancestor
                // HoverHandler to receive the consumed event.
                readonly property bool pointerHovered: videoPointer.hovered
                readonly property point pointerPosition: videoSurface.mapToItem(rootPlayer, videoPointer.point.position)

                VideoSurface {
                    id: videoSurface
                    objectName: "playerVideoSurface"

                    anchors.fill: parent

                    // With regard to `ViewBlockingRectangle`, we
                    // do not need to prevent painting anything
                    // behind because there is already nothing
                    // behind (unlike pip player):
                    renderingEnabled: false

                    videoSurfaceProvider: MainCtx.floatingPlayer ? null : MainCtx.videoSurfaceProvider

                    visible: MainCtx.hasEmbededVideo

                    focus: true

                    HoverHandler { id: videoPointer; onPointChanged: chrome.pointerMoved(videoSurface.mapToItem(rootPlayer,point.position)) }

                    cursorShape: playerSpecializationLoader.cursorShape

                    function onMouseEvent() {
                        //short interval for mouse events
                        if (Player.isInteractive)
                            interactiveAutoHideTimer.restart()

                    }

                    Component.onCompleted: {
                        mouseMoved.connect(videoSurface.onMouseEvent)
                        mousePressed.connect(videoSurface.onMouseEvent)
                        mousePressed.connect(() => { rootPlayer._keyboardNavigation = false })
                        mouseReleased.connect(videoSurface.onMouseEvent)
                        mouseDblClicked.connect(videoSurface.onMouseEvent)
                    }

                    Binding on cursorShape {
                        when: !chrome.topVisible && !chrome.bottomVisible
                            && !interactiveAutoHideTimer.running
                        value: Qt.BlankCursor
                    }

                    TouchDragHandler {

                    }
                }

                component FadeRectangle : Rectangle {
                    implicitHeight: rootPlayer.implicitFadeRectangleHeight

                    SGManipulator {
                        // The rectangle is the bottom-most item in the interface,
                        // it does not need blending even though it is not opaque.
                        // Since `Rectangle` does not provide explicit control over
                        // blending, we are using `SGManipulator`:
                        blending: false
                    }
                }

                FadeRectangle {
                    anchors.top: parent.top
                    anchors.left: parent.left
                    anchors.right: parent.right

                    opacity: topBar.opacity
                    visible: rootPlayer.displayFadeRectangles

                    gradient: Gradient {
                        GradientStop { position: 0; color: Qt.rgba(0, 0, 0, .8) }
                        GradientStop { position: 1; color: "transparent" }
                    }
                }

                FadeRectangle {
                    anchors.bottom: parent.bottom
                    anchors.left: parent.left
                    anchors.right: parent.right

                    opacity: controlBar.opacity

                    gradient: Gradient {
                        GradientStop { position: 0; color: "transparent" }
                        GradientStop { position: .64; color: Qt.rgba(0, 0, 0, .8) }
                        GradientStop { position: 1; color: "black" }
                    }

                    visible: rootPlayer.displayFadeRectangles && !(controlBar.background && controlBar.background.visible)
                }
            }
        }

        Component {
            id: audioComponent

            FocusScope {
                id: audioFocusScope
                objectName: "playerAudioView"
                // Audio

                focus: true

                property real topPadding: playerSpecializationLoader.topPadding
                property real bottomPadding: playerSpecializationLoader.bottomPadding

                // Whether the full lyrics view is active
                readonly property bool lyricsMode: MainCtx.lyricsMode
                readonly property bool lyricsLayoutActive: lyricsMode
                                                        && Player.hasLyrics
                                                        && centerContent.width > VLCStyle.colWidth(6)

                // Reset sync when entering lyrics mode
                onLyricsModeChanged: {
                    if (lyricsMode && lyricsLoader.item)
                        lyricsLoader.item.lyricsSyncToPlayback = true
                }

                // background image
                Widgets.DualKawaseBlur {
                    id: blurredBackground

                    // Six pass is free here since we release the intermediate layers
                    // through unsetting `live` (see `liveTimer`):
                    mode: Widgets.DualKawaseBlur.Mode.SixPass
                    radius: 2

                    // We disable live when everything settles through `liveTimer`,
                    // which is important to release intermediate layers with static
                    // source:
                    live: true

                    //destination aspect ratio
                    readonly property real dar: parent.width / parent.height

                    anchors.centerIn: parent
                    width: (cover.sar < dar) ? parent.width :  parent.height * cover.sar
                    height: (cover.sar < dar) ? parent.width / cover.sar :  parent.height

                    source: textureProviderIndirection

                    postprocess: true
                    tint: Theme.palette?.isDark ? "black" : "white"
                    tintStrength: 0.5
                    backgroundColor: Theme.bg.primary

                    Theme.colorSet: Theme.View

                    // The window naturally clips the content, but having this saves some
                    // video memory, depending on the excess content in the last layer:
                    viewportRect: Qt.rect((width - parent.width) / 2, (height - parent.height) / 2, parent.width, parent.height)

                    sourceTextureProviderObserver.onTextureChanged: {
                        liveTimer.transientTurnOnLive()
                    }

                    TextureProviderIndirection {
                        id: textureProviderIndirection

                        // This should not be necessary anymore since `DualKawaseBlur`
                        // does not create layer for the source implicitly as `MultiEffect`
                        // or `FastBlur` does as they deem necessary (in this case, it
                        // is not necessary). But due to a Qt bug when `mipmap: true` is
                        // used where texture sampling becomes broken, we need this as
                        // `QSGTextureView` has a workaround for that bug. This is totally
                        // acceptable as there is virtually no overhead.
                        source: cover
                    }

                    Component.onCompleted: {
                        // Blur layers are effect-size dependent, so once the user starts resizing the window (hence the effect),
                        // we should either momentarily turn on live, or repeatedly call `scheduleUpdate()`. Due to the optimization,
                        // calling `scheduleUpdate()` would continuously create and release intermediate layers, which would be a
                        // really bad idea. So instead, we turn on live and after some time passes turn it off again.
                        widthChanged.connect(liveTimer, liveTimer.transientTurnOnLive)
                        heightChanged.connect(liveTimer, liveTimer.transientTurnOnLive)

                        // In case texture provider observer never signals texture change:
                        liveTimer.transientTurnOnLive()
                    }

                    Timer {
                        id: liveTimer

                        repeat: false
                        interval: VLCStyle.duration_humanMoment

                        function transientTurnOnLive() {
                            if (!blurredBackground.sourceTextureIsValid)
                                return
                            blurredBackground.live = true
                            liveTimer.restart()
                        }

                        onTriggered: {
                            blurredBackground.live = false
                        }
                    }
                }

                MouseArea {
                    id: centerContent

                    Theme.colorSet: Theme.View

                    anchors.fill: parent
                    anchors.topMargin: VLCStyle.margin_xsmall + audioFocusScope.topPadding
                    anchors.bottomMargin: VLCStyle.margin_xsmall + audioFocusScope.bottomPadding

                    onWheel: (wheel) => {
                        wheel.accepted = true
                        wheelToVlc.qmlWheelEvent(wheel)
                    }

                    TouchDragHandler {
                        wheelToVLCConverter: wheelToVlc
                    }

                    WheelToVLCConverter {
                        id: wheelToVlc

                        onVlcWheelKey: (key) => MainCtx.sendVLCHotkey(key)
                    }

                    // â”€â”€ Two-panel lyrics layout â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
                    Item {
                        id: leftSideParent

                        visible: (opacity > 0.0) || (width > 0.0)

                        opacity: (lyricsLoader.item ? 1.0 : 0.0)

                        Behavior on opacity {
                            id: opacityBehavior

                            enabled: false

                            NumberAnimation {
                                duration: VLCStyle.duration_long

                                easing.type: Easing.InOutSine
                            }

                            Component.onCompleted: {
                                // The animation should not be used at initialization:
                                Qt.callLater(() => { opacityBehavior.enabled = true })
                            }
                        }

                        anchors.top: parent.top
                        anchors.topMargin: VLCStyle.margin_large
                        anchors.bottom: parent.bottom
                        anchors.left: parent.left

                        width: lyricsLoader.item ? (parent.width * 0.6) : 0.0

                        Behavior on width {
                            id: widthBehavior

                            enabled: false

                            NumberAnimation {
                                duration: VLCStyle.duration_long

                                easing.type: Easing.InOutSine
                            }

                            Component.onCompleted: {
                                // The animation should not be used at initialization:
                                Qt.callLater(() => { widthBehavior.enabled = true })
                            }
                        }

                        Loader {
                            id: lyricsLoader

                            active: audioFocusScope.lyricsLayoutActive
                            sourceComponent: T.Pane {
                                // Swallow wheel events so scrolling the lyrics
                                // does not bubble up to the player and change
                                // the volume.
                                wheelEnabled: true

                                // Expose the inner Flickable's sync flag so the
                                // Loader's `item.lyricsSyncToPlayback` reaches
                                // through to LyricsFlickable in both directions.
                                property alias lyricsSyncToPlayback: lyricsFlickable.lyricsSyncToPlayback

                                implicitWidth: Math.max(implicitBackgroundWidth + leftInset + rightInset,
                                                        implicitContentWidth + leftPadding + rightPadding)
                                implicitHeight: Math.max(implicitBackgroundHeight + topInset + bottomInset,
                                                         implicitContentHeight + topPadding + bottomPadding)

                                contentItem: LyricsFlickable {
                                    id: lyricsFlickable

                                    onPlayerPositionChangeRequested: (time) => {
                                        Player.setTime(time)
                                        lyricsFlickable.lyricsSyncToPlayback = true
                                    }
                                }
                            }
                            anchors.left: parent.left
                            anchors.right: parent.right
                            anchors.verticalCenter: parent.verticalCenter

                            height: Math.min(implicitHeight, parent.height)
                        }
                    }

                    Item {
                        id: rightSideParent

                        visible: leftSideParent.visible

                        anchors.top: parent.top
                        anchors.topMargin: VLCStyle.margin_large
                        anchors.right: parent.right
                        anchors.bottom: parent.bottom
                        anchors.left: leftSideParent.right
                    }

                    ColumnLayout {
                        parent: leftSideParent.visible ? rightSideParent : centerContent

                        anchors.centerIn: parent
                        spacing: 0

                        Item {
                            id: coverItem
                            Layout.preferredHeight: rootPlayer.height / sizeConstant
                            Layout.preferredWidth: cover.paintedWidth
                            Layout.maximumHeight: centerContent.height
                            Layout.alignment: Qt.AlignHCenter

                            readonly property real sizeConstant: 2.7182

                            Image {
                                id: cover

                                //source aspect ratio
                                readonly property real sar: paintedWidth / paintedHeight
                                readonly property int maximumWidth: Helpers.alignUp((Screen.desktopAvailableWidth * eDPR / coverItem.sizeConstant), 32)
                                readonly property int maximumHeight: Helpers.alignUp((Screen.desktopAvailableHeight * eDPR / coverItem.sizeConstant), 32)

                                readonly property int maximumSize: Math.min(maximumWidth, maximumHeight)

                                readonly property real eDPR: MainCtx.effectiveDevicePixelRatio(Window.window)

                                readonly property url targetSource: VLCAccessImage.uri(rootPlayer.coverSource)

                                anchors.top: parent.top
                                anchors.bottom: parent.bottom
                                anchors.horizontalCenter: parent.horizontalCenter
                                source: targetSource
                                fillMode: Image.PreserveAspectFit
                                mipmap: true
                                cache: false
                                asynchronous: true

                                onTargetSourceChanged: {
                                    cover.source = targetSource
                                }

                                onSourceChanged: {
                                    liveTimer.transientTurnOnLive()
                                }

                                onStatusChanged: {
                                    if (status === Image.Error) {
                                        cover.source = VLCStyle.noArtAlbumCover
                                    }
                                }

                                sourceSize: Qt.size(maximumSize, maximumSize)

                                Accessible.role: Accessible.Graphic
                                Accessible.name: qsTr("Cover")

                                Component.onCompleted: {
                                    // After the update on source change, there can be another update when the mipmaps are generated.
                                    // We intentionally do not wait for this, initially using non-mipmapped source should be okay. As
                                    // the user should not be greeted with a black background until the mipmaps are ready, let alone
                                    // the possibility of knowing if the mipmaps are actually going to be ready as expected.
                                    // If the texture is not valid yet (which is signalled the latest), blur effect is going to queue
                                    // an update itself similar to the case when the source itself changes, so we do not check validity
                                    // of the texture here.
                                    blurredBackground.sourceTextureProviderObserver.hasMipmapsChanged.connect(blurredBackground,
                                                                                                              (hasMipmaps /*: bool */) => {
                                                                                                                  if (hasMipmaps) {
                                                                                                                      blurredBackground.scheduleUpdate()
                                                                                                                  }
                                                                                                              })
                                }

                                Widgets.RoundedRectangleShadow {
                                    color: Qt.rgba(0, 0, 0, .18)
                                    yOffset: VLCStyle.dp(24, VLCStyle.scale)
                                    blurRadius: VLCStyle.dp(54, VLCStyle.scale)
                                }

                                Widgets.RoundedRectangleShadow {
                                    color: Qt.rgba(0, 0, 0, .22)
                                    yOffset: VLCStyle.dp(5, VLCStyle.scale)
                                    blurRadius: VLCStyle.dp(14, VLCStyle.scale)
                                }
                            }
                        }

                        Widgets.SubtitleLabel {
                            id: albumLabel

                            Layout.alignment: Qt.AlignHCenter
                            Layout.topMargin: VLCStyle.margin_xxlarge

                            Binding on visible {
                                delayed: true
                                when: albumLabel.componentCompleted
                                value: centerContent.height > (albumLabel.y + albumLabel.height)
                            }

                            text: Player.album
                            font.pixelSize: VLCStyle.fontSize_xxlarge
                            horizontalAlignment: Text.AlignHCenter
                            color: centerContent.Theme.fg.primary
                            Accessible.description: qsTr("album")

                            property bool componentCompleted: false

                            Component.onCompleted: {
                                componentCompleted = true
                            }
                        }

                        Widgets.MenuLabel {
                            id: artistLabel

                            Layout.alignment: Qt.AlignHCenter
                            Layout.topMargin: VLCStyle.margin_small

                            Binding on visible {
                                delayed: true
                                when: artistLabel.componentCompleted
                                value: centerContent.height > (artistLabel.y + artistLabel.height)
                            }

                            text: Player.artist
                            font.weight: Font.Light
                            horizontalAlignment: Text.AlignHCenter
                            color: centerContent.Theme.fg.primary
                            Accessible.description: qsTr("artist")

                            property bool componentCompleted: false

                            Component.onCompleted: {
                                componentCompleted = true
                            }
                        }

                        Widgets.SubtitleLabel {
                            id: lyricsLabel

                            Layout.alignment: Qt.AlignHCenter
                            Layout.topMargin: VLCStyle.margin_large
                            // Pin width and height so the surrounding centered
                            // column does not shift when the current lyric
                            // changes between empty / 1 line / 2 lines. Text
                            // exceeding two lines wraps then elides on line 2.
                            Layout.preferredWidth: parent.parent.width - VLCStyle.margin_xlarge * 2
                            Layout.preferredHeight: (lyricsLabelTextMetrics.height * 2) + VLCStyle.margin_xxxsmall

                            visible: false

                            Binding on visible {
                                delayed: true
                                when: lyricsLabel.componentCompleted

                                // Stay visible (reserving the 2-line slot) for the
                                // entire track when it has any lyrics, so the
                                // layout does not collapse between lyric lines.
                                value: Player.hasLyrics && !audioFocusScope.lyricsLayoutActive &&
                                       (centerContent.height > (lyricsLabel.y + lyricsLabel.height))
                            }

                            property bool componentCompleted: false

                            Component.onCompleted: {
                                componentCompleted = true
                            }

                            elide: Text.ElideRight

                            text: Player.currentLyric.text
                            font.pixelSize: VLCStyle.fontSize_xlarge
                            font.weight: Font.DemiBold
                            horizontalAlignment: Text.AlignHCenter
                            verticalAlignment: Text.AlignVCenter
                            wrapMode: Text.WordWrap
                            color: centerContent.Theme.fg.primary

                            // TODO: Do not use `Binding` when minimum Qt is 6.12:
                            Binding {
                                target: lyricsLabel
                                property: "mutabilityGroup"
                                when: (lyricsLabel.mutabilityGroup !== undefined)
                                value: (Player.playingState === Player.PLAYING_STATE_PLAYING) ? Item.ModerateMutabilityGroup
                                                                                              : Item.StaticMutabilityGroup
                            }

                            TextMetrics {
                                id: lyricsLabelTextMetrics
                                font: lyricsLabel.font
                                text: "TEXT"
                            }

                            Accessible.role: Accessible.StaticText
                            Accessible.name: qsTr("Lyrics")
                            Accessible.description: text
                        }

                        Widgets.NavigableRow {
                            id: audioControls

                            Layout.alignment: Qt.AlignHCenter
                            Layout.topMargin: VLCStyle.margin_large

                            Binding on visible {
                                delayed: true
                                when: audioControls.componentCompleted
                                value: Player.videoTracks.count === 0 && centerContent.height > (audioControls.y + audioControls.height)
                            }

                            focus: true
                            spacing: VLCStyle.margin_xxsmall
                            Navigation.parentItem: rootPlayer
                            Navigation.upItem: topBar
                            Navigation.downItem: syncToPlaybackCheckBox

                            property bool componentCompleted: false

                            Component.onCompleted: {
                                componentCompleted = true
                            }

                            Widgets.IconToolButton {
                                text: VLCIcons.skip_back
                                font.pixelSize: VLCStyle.icon_audioPlayerButton
                                onClicked: Player.jumpBwd()
                                description: qsTr("Step back")

                                AccessibleCompat.id: "audioStepBackButton"
                            }

                            Widgets.IconToolButton {
                                text: VLCIcons.visualization
                                font.pixelSize: VLCStyle.icon_audioPlayerButton
                                onClicked: Player.toggleVisualization()
                                description: qsTr("Visualization")

                                AccessibleCompat.id: "audioVisualizationButton"
                            }

                            Widgets.IconToolButton {
                                text: VLCIcons.topbar_music
                                font.pixelSize: VLCStyle.icon_audioPlayerButton
                                visible: Player.hasLyrics
                                checked: MainCtx.lyricsMode
                                onClicked: MainCtx.lyricsMode = !MainCtx.lyricsMode
                                description: qsTr("Lyrics")

                                Accessible.role: Accessible.Button
                                Accessible.name: qsTr("Toggle lyrics view")
                                AccessibleCompat.id: "audioLyricsButton"
                            }

                            Widgets.IconToolButton{
                                text: VLCIcons.skip_for
                                font.pixelSize: VLCStyle.icon_audioPlayerButton
                                onClicked: Player.jumpFwd()
                                description: qsTr("Step forward")

                                AccessibleCompat.id: "audioStepForwardButton"
                            }
                        }

                        // "Sync to Playback" checkbox pinned to bottom of right panel
                        Widgets.CheckBoxExt {
                            id: syncToPlaybackCheckBox

                            Layout.alignment: Qt.AlignHCenter
                            Layout.topMargin: VLCStyle.margin_small

                            visible: false

                            Binding on visible {
                                delayed: true
                                when: syncToPlaybackCheckBox.componentCompleted
                                value: audioFocusScope.lyricsLayoutActive &&
                                       centerContent.height > (syncToPlaybackCheckBox.y + syncToPlaybackCheckBox.height)
                            }

                            property bool componentCompleted: false

                            Component.onCompleted: {
                                componentCompleted = true
                            }

                            text: qsTr("Sync lyrics to playback")
                            // Use a Binding element rather than an inline binding
                            // so manual clicks (which write `checked` directly)
                            // don't permanently break the source-of-truth link.
                            Binding on checked {
                                when: lyricsLoader.item
                                value: lyricsLoader.item ? lyricsLoader.item.lyricsSyncToPlayback : true
                                restoreMode: Binding.RestoreBindingOrValue
                            }
                            onClicked: {
                                if (lyricsLoader.item)
                                    lyricsLoader.item.lyricsSyncToPlayback = checked
                            }

                            Accessible.role: Accessible.CheckBox
                            Accessible.name: qsTr("Sync lyrics to playback position")
                            AccessibleCompat.id: "syncToPlaybackCheckBox"

                            Navigation.parentItem: rootPlayer
                            Navigation.upItem: audioControls
                            Navigation.downItem: Player.isInteractive ? toggleControlBarButton : controlBar
                        }
                    }

                    Widgets.SubtitleLabel {
                        id: labelVolume

                        anchors.right: parent.right
                        anchors.top: parent.top

                        anchors.rightMargin: VLCStyle.margin_normal
                        anchors.topMargin: VLCStyle.margin_xxsmall

                        visible: false

                        text: qsTr("Volume %1%").arg(Math.round(Player.volume * 100))

                        color: centerContent.Theme.fg.primary

                        font.weight: Font.Normal

                        Connections {
                            target: Player

                            function onVolumeChanged() {
                                animationVolume.restart()
                            }
                        }

                        SequentialAnimation {
                            id: animationVolume

                            PropertyAction { target: labelVolume; property: "visible"; value: true }

                            PauseAnimation { duration: VLCStyle.duration_humanMoment }

                            PropertyAction { target: labelVolume; property: "visible"; value: false }
                        }
                    }

                }
            }
        }
    }

    RedesignTopBar {
        id: topBar
        anchors.top: parent.top
        anchors.left: parent.left
        anchors.right: parent.right
        z: 2
        title: Player.name
        checkedControls:controlBar.checkedControls
        showCSD: MainCtx.clientSideDecoration && !chrome.fullscreen
        visible: chrome.topVisible
        opacity: chrome.fullscreen ? MainCtx.pinOpacity : 1
        onHideChromeRequested: MainCtx.minimalView = true
        onActionRequested:(key,invoker)=>{
            if(["audio","subtitles","tools","speed","zoom","queue","showQueue","more"].includes(key))controlBar.activate(key,invoker)
            else rootPlayer.layoutAction(key,invoker)
        }
        onBrowseFolderRequested: {
            if (!MainCtx.mediaLibraryAvailable) { MainCtx.playerView = false; return }
            rootPlayer.libraryFolder = MainCtx.folderMRL(Player.url)
            if (rootPlayer.libraryVisible && libraryBrowser.item) libraryBrowser.item.openAddress(rootPlayer.libraryFolder.toString())
            else rootPlayer.libraryVisible = true
        }
        onBrowseRequested: { rootPlayer.libraryFolder = ""; if (!MainCtx.mediaLibraryAvailable) MainCtx.playerView = false; else { rootPlayer.libraryVisible = !rootPlayer.libraryVisible; if (rootPlayer.libraryVisible) libraryBrowser.forceActiveFocus(); else topBar.forceActiveFocus() } }
        onBackRequested: {
            if (MainCtx.hasEmbededVideo && !MainCtx.canShowVideoPIP)
                MainPlaylistController.stop()
            MainCtx.playerView = false
        }
        Navigation.parentItem: rootPlayer
        Navigation.downItem: controlBar
    }

    Loader {
        id: libraryBrowser
        objectName: "playerLibraryBrowser"
        active: rootPlayer.libraryVisible
        anchors.top: topBar.bottom; anchors.bottom: controlBar.top; anchors.left: parent.left
        width: active ? Math.min(PlayerStyle.px(427),rootPlayer.width-PlayerStyle.px(180)) : 0
        z: 2
        source: active ? "qrc:///qt/qml/VLC/Player/PlayerLibrary.qml" : ""
        onLoaded: { item.compact = true; if (rootPlayer.libraryFolder.toString()) item.openAddress(rootPlayer.libraryFolder.toString());else if(rootPlayer.layoutLibrarySection)item.navigate(rootPlayer.layoutLibrarySection) }
        Connections {
            target: libraryBrowser.item
            function onCloseRequested() { rootPlayer.libraryVisible = false; topBar.forceActiveFocus() }
            function onExpandRequested() { rootPlayer.libraryVisible = false; MainCtx.playerView = false }
        }
    }

    Connections {
        target: MainCtx
        function onToggleFileBrowserRequested() { topBar.browseRequested() }
    }

    Rectangle {
        id: shortcutFeedback
        objectName: "shortcutFeedback"
        property string actionText: ""
        property string keyText: ""
        anchors.horizontalCenter: parent.horizontalCenter
        anchors.top: topBar.bottom
        anchors.topMargin: PlayerStyle.px(24)
        width: Math.min(parent.width - PlayerStyle.px(40), feedbackText.implicitWidth + PlayerStyle.px(40))
        height: feedbackText.implicitHeight + PlayerStyle.px(24)
        radius: PlayerStyle.px(10); color: PlayerStyle.panel
        visible: feedbackTimer.running
        z: 8
        Text {
            id: feedbackText
            anchors.centerIn: parent
            width: Math.min(implicitWidth,parent.width - PlayerStyle.px(40))
            text: shortcutFeedback.actionText + (shortcutFeedback.keyText ? "  [" + shortcutFeedback.keyText + "]" : "")
            textFormat: Text.PlainText; wrapMode: Text.WordWrap
            color: PlayerStyle.foreground; font.family: PlayerStyle.fontFamily; font.pixelSize: PlayerStyle.px(16)
            Accessible.name: text; AccessibleCompat.id: "shortcutFeedbackText"
        }
        Timer { id: feedbackTimer; repeat: false }
        Connections {
            target: MainCtx
            function onHotkeyFeedback(action,shortcut,duration) {
                shortcutFeedback.actionText=action; shortcutFeedback.keyText=shortcut
                feedbackTimer.interval=duration; feedbackTimer.restart()
            }
        }
    }

    Connections {
        target: MainCtx
        function onHidePlayerChromeRequested() { MainCtx.minimalView = true }
    }

    PlayerResume {
        anchors.horizontalCenter: parent.horizontalCenter
        anchors.bottom: controlBar.top
        anchors.bottomMargin: PlayerStyle.px(24)
        width: Math.min(PlayerStyle.px(519), parent.width - PlayerStyle.px(40))
        visible: Player.canRestorePlayback && !chrome.hidden
        z: 3
    }

    Loader {
        id: playlistpopup

        z: 2
        anchors {
            top: parent.top
            topMargin: PlayerStyle.px(60)
            right: parent.right
            rightMargin: PlayerStyle.px(20)
            bottom: controlBar.top
            bottomMargin: PlayerStyle.px(20)
        }

        focus: false

        active: MainCtx.playqueuePanel.docked

        //initial state value is "", using a binding avoid animation on startup
        Binding on state {
            when: playlistVisibility.started
            value: (status === Loader.Ready && playlistVisibility.isPlaylistVisible && !chrome.hidden) ? "expanded" : "retracted"
        }

        Component.onCompleted: {
            Qt.callLater(() => { playlistTransition.enabled = true; })
        }

        states: [
            State {
                name: "expanded"
                PropertyChanges {
                    playlistpopup.width: playlistpopup.implicitWidth
                    playlistpopup.visible: true
                }
           }, State {
                name: "retracted"
                PropertyChanges {
                    playlistpopup.width: 0
                    playlistpopup.visible: false
                }
           }
        ]

        transitions: Transition {
            id: playlistTransition
            enabled: false

            from: "retracted"; to: "expanded";
            reversible: true

            SequentialAnimation {
                PropertyAction { property: "visible" }

                NumberAnimation {
                    property: "width"
                    duration: VLCStyle.duration_short
                    easing.type: Easing.InOutSine
                }
            }
        }

        sourceComponent: PlaylistPane {
            id: playlistView

            property real maximumWidth: Math.max(minimumWidth, (rootPlayer.width + playlistView.rightPadding) / 2)

            implicitWidth: Math.min(PlayerStyle.px(400), rootPlayer.width - PlayerStyle.px(40))
            height: playlistpopup.height

            useAcrylic: false
            focus: true

            wheelEnabled: true

            redesigned: true
            positionTab:rootPlayer.layoutQueueTab
            padding: 0

            background: LibraryGlass {
                // Capture only the content under this in-scene panel. Capturing
                // rootPlayer here would include the queue itself recursively.
                backgroundSource: playerSpecializationLoader
                active: playlistpopup.visible
                radius: PlayerStyle.px(10)
            }

            view.fadingEdge.pixelAlignedForDPR: !controlBar.visible

            Navigation.parentItem: rootPlayer
            Navigation.upItem: topBar
            Navigation.downItem: Player.isInteractive ? toggleControlBarButton : controlBar
            Navigation.leftAction: closePlaylist
            Navigation.cancelAction: closePlaylist

            function closePlaylist() {
                playlistVisibility.togglePlaylistVisibility()
                controlBar.forceActiveFocus()
            }



        }
    }

    Dialogs {
        z: 10
        bgContent: rootPlayer

        anchors {
            bottom: controlBar.visible ? controlBar.top : rootPlayer.bottom
            left: parent.left
            right: parent.right

            bottomMargin: (rootPlayer._controlsUnderVideo || !controlBar.visible)
                          ? 0 : - VLCStyle.margin_large
        }
    }

    Timer {
        // NavigationBox's visibility depends on this timer
        id: interactiveAutoHideTimer
        running: false
        repeat: false
        interval: 3000
    }

    NavigationBox {
        id: navBox
        visible: Player.isInteractive && navBox.show
                    && (interactiveAutoHideTimer.running
                    || navBox.hovered || !MainCtx.hasEmbededVideo)

        x: rootPlayer.x + VLCStyle.margin_normal + VLCStyle.applicationHorizontalMargin
        y: controlBar.y - navBox.height - VLCStyle.margin_normal

        dragXMin: 0
        dragXMax: rootPlayer.width - navBox.width
        dragYMin: 0
        dragYMax: rootPlayer.height - navBox.height

        Drag.onDragStarted: (controlId) => {
            navBox.x = drag.x
            navBox.y = drag.y
        }
    }

    Connections {
        target: MainCtx
        function onNavBoxToggled() { interactiveAutoHideTimer.restart() }
    }

    Connections {
        target: rootPlayer
        function onWidthChanged() {
            if (navBox.x > navBox.dragXMax)
                navBox.x = navBox.dragXMax
        }
        function onHeightChanged() {
            if (navBox.y > navBox.dragYMax)
                navBox.y = navBox.dragYMax
        }
    }

    Widgets.ButtonExt {
        id: toggleControlBarButton
        visible: Player.isInteractive
                 && MainCtx.hasEmbededVideo
                 && !(MainCtx.pinVideoControls && !Player.fullscreen)
                 && (interactiveAutoHideTimer.running === true
                     || controlBar.visible || toggleControlBarButton.hovered)
        focus: true
        anchors {
            bottom: controlBar.visible ? controlBar.top : parent.bottom
            horizontalCenter: parent.horizontalCenter
        }
        iconSize: VLCStyle.icon_large
        iconTxt: controlBar.visible ? VLCIcons.expand : VLCIcons.expand_inverted

        Navigation.parentItem: rootPlayer
        Navigation.upItem: playlistVisibility.isPlaylistVisible ? playlistpopup : (MainCtx.hasEmbededVideo ? playerSpecializationLoader : topBar)
        Navigation.downItem: controlBar

        onClicked:{
            MainCtx.minimalView=!MainCtx.minimalView;
        }
    }

    Widgets.FloatingNotification {
        id: notif

        anchors {
            bottom: controlBar.top
            left: parent.left
            right: parent.right
            margins: VLCStyle.margin_large
        }
    }

    // Keep subtitles clear of the bottom controls while they overlay the
    // video (for example the persistent controls of a paused video).
    readonly property real _subtitleClearance: {
        const video = playerSpecializationLoader
        // The floating player owns the video then; its controls sit below the picture.
        if (!MainCtx.hasEmbededVideo || MainCtx.floatingPlayer || !Player.hasVideoOutput || rootPlayer._controlsUnderVideo
                || !controlBar.visible || controlBar.opacity <= 0 || video.height <= 0)
            return 0
        const covered = video.y + video.height - controlBar.y
        return covered > 0 ? Math.min(covered / video.height, 0.5) : 0
    }
    on_SubtitleClearanceChanged: Player.setSubtitleClearance(_subtitleClearance)

    RedesignControlBar {
        id: controlBar
        anchors.bottom: parent.bottom
        anchors.left: parent.left
        anchors.right: parent.right
        z: 2
        popupParent: rootPlayer
        visible: chrome.bottomVisible
        opacity: chrome.fullscreen ? MainCtx.pinOpacity : 1
        queueVisible: playlistVisibility.isPlaylistVisible
        onHideChromeRequested:MainCtx.minimalView=true
        onToggleQueue: playlistVisibility.togglePlaylistVisibility()
        onExternalActionRequested:(key,invoker)=>rootPlayer.layoutAction(key,invoker)
        Navigation.parentItem: rootPlayer
        Navigation.upItem: topBar
    }

    QmlAudioContextMenu {
        id: audioContextMenu

        ctx: MainCtx
    }

    PlayerLayoutEditor { anchors.fill:parent;z:10 }

    TapHandler {
        acceptedButtons: Qt.RightButton
        enabled: !MainCtx.hasEmbededVideo && !PlayerCustomization.editing

        onTapped: (eventPoint, button) => {
            if (button & Qt.RightButton) {
                audioContextMenu.popup(eventPoint.globalPosition)
            }
        }
    }

    MouseArea {
        anchors.fill: parent
        acceptedButtons: Qt.BackButton
        enabled: !PlayerCustomization.editing
        propagateComposedEvents: true
        cursorShape: undefined
        onClicked: {
            MainCtx.playerView = false
        }
    }

    //filter key events to keep toolbar
    //visible when user navigates within the control bar
    KeyEventFilter {
    id: filter
    target: MainCtx.intfMainWindow

        Keys.onPressed: (event) => {
            // ItemKeyEventFilter treats a QML handler as accepting the event
            // unless explicitly released. Observe navigation without stealing
            // playback hotkeys or the queue's press/release activation pair.
            event.accepted = false
            if (Player.isInteractive)
                interactiveAutoHideTimer.restart()
            if (event.key === Qt.Key_Tab || event.key === Qt.Key_Backtab ||
                event.key === Qt.Key_Left || event.key === Qt.Key_Right ||
                event.key === Qt.Key_Up || event.key === Qt.Key_Down) {
                rootPlayer._keyboardNavigation = true
                if (event.key === Qt.Key_Tab || event.key === Qt.Key_Backtab)
                    MainCtx.minimalView = false
            }
            if (event.key === Qt.Key_Escape && chrome.hidden) {
                MainCtx.minimalView = false
                event.accepted = true
            }
        }
    }
}
