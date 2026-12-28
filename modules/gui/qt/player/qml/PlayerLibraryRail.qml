// SPDX-License-Identifier: GPL-2.0-or-later
// Navigation rail of the media library: sections, Add item and pins.
import QtQuick
import QtQuick.Window
import QtQuick.Templates as T
import QtQuick.Controls.impl
import VLC.MainInterface
import VLC.Player
import VLC.Util

Rectangle {
    id: rail
    property bool compact: false
    property string section: ""
    property var pins: []
    property alias addItem: addItem
    signal navigateRequested(string key)
    signal pinRequested(var pin)
    signal addRequested()
    readonly property var navigation: [
        {key:"home", title:qsTr("Home"), glyph:"home"},
        {key:"videos", title:qsTr("Videos"), glyph:"library-videos"},
        {key:"music", title:qsTr("Music"), glyph:"library-music"},
        {key:"network", title:qsTr("Network"), glyph:"network"},
        {key:"playlists", title:qsTr("Playlists"), glyph:"library-playlists"},
        {key:"recent", title:qsTr("Recent"), glyph:"recent"}
    ]
    x: compact ? 0 : PlayerStyle.px(8)
    y: compact ? 0 : PlayerStyle.px(8)
    width: PlayerStyle.px(compact ? 50 : 200)
    height: parent.height - (compact ? 0 : PlayerStyle.px(16))
    radius: compact ? 0 : PlayerStyle.px(6)
    color: PlayerStyle.dark ? "#1b1b1b" : "#d5d5d5"
    component Label: Text {
        color: PlayerStyle.foreground
        font.family: PlayerStyle.fontFamily
        font.pixelSize: PlayerStyle.px(14)
        textFormat: Text.PlainText
        elide: Text.ElideRight
    }
    Flickable {
        id: navigationViewport
        anchors.fill: parent
        contentHeight: navigationColumn.height
        clip: true
        function keepFocusVisible() {
            const item = navigationViewport.Window.window ? navigationViewport.Window.window.activeFocusItem : null
            if (!item || item.parent !== navigationColumn) return
            const top = navigationColumn.y+item.y
            if (top < contentY) contentY = Math.max(0,top)
            else if (top+item.height > contentY+height) contentY = Math.max(0,top+item.height-height)
        }
        onHeightChanged: keepFocusVisible()
        Connections { target: navigationViewport.Window.window; function onActiveFocusItemChanged() { navigationViewport.keepFocusVisible() } }
        Column {
            id: navigationColumn
            y: PlayerStyle.px(rail.compact ? 1 : 5)
            width: parent.width
            Repeater {
                model: rail.navigation
                delegate: T.Button {
                    id: nav
                    required property var modelData
                    width: rail.width
                    height: PlayerStyle.px(46)
                    hoverEnabled: true; activeFocusOnTab: true
                    Accessible.name: modelData.title
                    AccessibleCompat.id: "libraryNav_" + modelData.key
                    Accessible.onPressAction: clicked()
                    onClicked: rail.navigateRequested(modelData.key)
                    background: Rectangle {
                        color: nav.hovered || nav.visualFocus ? PlayerStyle.hover : "transparent"
                        border.width: nav.visualFocus ? PlayerStyle.px(2) : 0; border.color: PlayerStyle.accent
                    }
                    readonly property bool current: rail.section === modelData.key || (modelData.key === "videos" && rail.section === "allVideos") || (modelData.key === "music" && ["songs","albums","artists","genres"].includes(rail.section))
                    contentItem: Item {
                        IconImage {
                            smooth: false
                            x: PlayerStyle.px(rail.compact ? 13 : 19); anchors.verticalCenter: parent.verticalCenter
                            width: PlayerStyle.px(24); height: width
                            sourceSize: Qt.size(width,height)
                            source: "qrc:/redesign/icons/" + nav.modelData.glyph + (nav.current && nav.modelData.key !== "recent" ? "-active" : "") + ".svg"
                            color: nav.current ? PlayerStyle.accent : PlayerStyle.foreground
                        }
                        Label {
                            visible: !rail.compact; x: PlayerStyle.px(54); width: parent.width - x - PlayerStyle.px(8)
                            anchors.verticalCenter: parent.verticalCenter; text: nav.modelData.title
                            color: nav.current ? (PlayerStyle.dark ? "#c6c6c6" : PlayerStyle.foreground) : PlayerStyle.foreground
                        }
                    }
                }
            }
            PlayerLibraryAction {
                id: addItem
                text: qsTr("Add item")
                padding: 0
                width: parent.width
                implicitHeight: PlayerStyle.px(46)
                AccessibleCompat.id: "libraryAddItem"
                onClicked: rail.addRequested()
                contentItem: Item {
                    IconImage { smooth: false; x: PlayerStyle.px(rail.compact ? 13 : 19); anchors.verticalCenter: parent.verticalCenter; width: PlayerStyle.px(24); height: width; sourceSize: Qt.size(width,height); source: "qrc:/redesign/icons/add.svg"; color: PlayerStyle.foreground }
                    Label { visible: !rail.compact; x: PlayerStyle.px(54); width: parent.width-x-PlayerStyle.px(8); anchors.verticalCenter: parent.verticalCenter; text: addItem.text }
                }
            }
            Repeater {
                model: rail.pins
                delegate: Component { PlayerLibraryAction {
                    required property var modelData
                    text: modelData.title; width: parent.width
                    onClicked: rail.pinRequested(modelData)
                    onPressAndHold: LibraryState.togglePin(modelData.id, modelData.title, modelData.section)
                } }
            }
        }
    }
}
