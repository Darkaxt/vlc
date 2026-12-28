// SPDX-License-Identifier: GPL-2.0-or-later
// Text button of the media library.
import QtQuick
import QtQuick.Templates as T
import VLC.Player

T.Button {
    id: action
    font.family: PlayerStyle.fontFamily
    font.pixelSize: PlayerStyle.px(14)
    padding: PlayerStyle.px(8)
    implicitHeight: PlayerStyle.px(34)
    implicitWidth: contentItem.implicitWidth + padding * 2
    hoverEnabled: true
    activeFocusOnTab: true
    // clicked() is the signal: the click() method needs Qt 6.8.
    Keys.onReturnPressed: clicked()
    Keys.onEnterPressed: clicked()
    Accessible.name: text
    Accessible.onPressAction: clicked()
    background: Rectangle {
        radius: PlayerStyle.px(4)
        color: action.down || action.hovered || action.checked ? PlayerStyle.hover : "transparent"
        border.color: PlayerStyle.accent; border.width: action.visualFocus ? PlayerStyle.px(2) : 0
    }
    contentItem: Text {
        text: action.text
        font: action.font
        color: PlayerStyle.foreground
        textFormat: Text.PlainText
        elide: Text.ElideRight
        verticalAlignment: Text.AlignVCenter
        opacity: action.enabled ? 1 : 0.4
    }
}
