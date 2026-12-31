package views

import (
	"testing"

	tea "charm.land/bubbletea/v2"
)

func TestChatInputKeepsShortcutLetters(t *testing.T) {
	v := streamTestView("standard", 0)
	v.chat.CancelStreaming()
	v.focus = FocusInput
	v.input.Focus()

	want := "plan quiet vivid debates?"
	for _, r := range want {
		nv, _ := v.Update(tea.KeyPressMsg{Code: r, Text: string(r)})
		v = nv.(*ChatView)
	}
	if got := v.input.Value(); got != want {
		t.Errorf("typed %q, input holds %q", want, got)
	}
}

func TestChatViewRendersBeforeWindowSizeIsKnown(t *testing.T) {
	v := streamTestView("standard", 0)
	v.SetSize(0, 0)
	_ = v.View()
}
