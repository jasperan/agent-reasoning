package views

import (
	"testing"
	"time"
)

func TestDecodeRateLeavesOutCallsThatAreNotStreamed(t *testing.T) {
	var rate decodeRate
	now := time.Now()
	var got float64
	for range 2 {
		for range 21 {
			got = rate.add(1, now)
			now = now.Add(50 * time.Millisecond)
		}
		now = now.Add(time.Minute) // scoring a branch streams nothing
	}
	if got < 19 || got > 21 {
		t.Errorf("rate = %.1f tok/s, want 20", got)
	}
}
