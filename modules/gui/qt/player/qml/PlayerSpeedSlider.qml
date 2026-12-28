// SPDX-License-Identifier: GPL-2.0-or-later
// Playback speed from 0.25x to 2x, keeping the direction of a reversed rate.
import QtQuick
import QtQuick.Templates as T
import VLC.Player

T.Slider {
    id: speedSlider
    from: 0.25; to: 2; stepSize: 0.01; padding: 0
    // Same stops and Shift behavior as PlaybackSpeed.qml: a drag snaps to
    // the common rates, holding Shift at any point of it adjusts finely.
    readonly property var stops: [0.25, 0.5, 0.75, 0.96, 1, 1.04, 1.25, 1.5, 1.75, 2]
    property bool fineAdjustment: false
    // Qt also reports a held arrow key as pressed; its small steps must not snap back.
    property bool pointerDrag: false
    readonly property real appliedValue: pressed && pointerDrag && !fineAdjustment ? snapped(value) : value
    Keys.onPressed: event => { pointerDrag = false; event.accepted = false }
    function followPointer(modifiers) { pointerDrag = true; fineAdjustment = modifiers === Qt.ShiftModifier }
    readonly property real appliedPosition: {
        const position = (appliedValue-from)/(to-from)
        return mirrored ? 1-position : position
    }
    function snapped(rate) {
        const stop = stops.find(candidate => Math.abs(rate-candidate) < 0.03)
        return stop === undefined ? rate : stop
    }
    // The modifiers of the last move stay until the release position is applied.
    onPressedChanged: if (!pressed) { pointerDrag = false; fineAdjustment = false }
    PointHandler {
        acceptedDevices: PointerDevice.Mouse | PointerDevice.TouchPad
        acceptedButtons: Qt.LeftButton
        onPointChanged: if (point.pressedButtons & Qt.LeftButton) speedSlider.followPointer(point.modifiers)
    }
    PointHandler {
        acceptedDevices: PointerDevice.TouchScreen
        onPointChanged: speedSlider.followPointer(point.modifiers)
    }
    enabled: Player.ratechangable && !Player.engineSwitching
    Accessible.name: qsTr("Playback speed")
    Accessible.description: qsTr("%1 times").arg(Math.abs(Player.rate))
    Binding on value { when: !speedSlider.pressed; value: Math.max(0.25,Math.min(2,Math.abs(Player.rate))); restoreMode: Binding.RestoreNone }
    onMoved: Player.rate=(Player.rate<0?-1:1)*appliedValue
    background: Rectangle {
        y: (speedSlider.height-height)/2; width: speedSlider.width; height: PlayerStyle.px(15); radius: PlayerStyle.px(6); color: PlayerStyle.timeline
        border.color: PlayerStyle.accent; border.width: speedSlider.visualFocus ? PlayerStyle.px(2) : 0
        Rectangle { width: parent.width*speedSlider.appliedPosition; height: parent.height; radius: parent.radius; color: PlayerStyle.accentWell }
        Repeater { model: 8; Rectangle { required property int index; x: (parent.width-PlayerStyle.px(4))*index/7; y: PlayerStyle.px(4); width: PlayerStyle.px(2); height: PlayerStyle.px(7); color: PlayerStyle.foreground; opacity: 0.18 } }
    }
    handle: Rectangle { x: speedSlider.appliedPosition*(speedSlider.availableWidth-width); y: (speedSlider.height-height)/2; width: PlayerStyle.px(8); height: PlayerStyle.px(24); radius: PlayerStyle.px(4); color: PlayerStyle.accent }
}
