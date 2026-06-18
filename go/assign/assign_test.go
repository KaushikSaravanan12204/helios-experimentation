package assign

import (
	"math"
	"testing"
)

var parityVariants = []Variant{
	{Name: "control", WeightBps: 3000},
	{Name: "treatment_a", WeightBps: 3500},
	{Name: "treatment_b", WeightBps: 3500},
}

func TestBucketParity(t *testing.T) {
	expected := map[string]int{
		"u0": 1617, "u1": 551, "u2": 7957, "u3": 1630, "u4": 6058,
		"u5": 4994, "u6": 2726, "u7": 6028, "u8": 100, "u9": 956,
	}
	for unit, want := range expected {
		if got := BucketOf(unit, "parity"); got != want {
			t.Errorf("bucket(%s) = %d, want %d", unit, got, want)
		}
	}
}

func TestVariantParity(t *testing.T) {
	expected := map[string]string{
		"u0": "control", "u2": "treatment_b", "u4": "treatment_a", "u8": "control",
	}
	for unit, want := range expected {
		if got := Assign(unit, "parity", parityVariants); got != want {
			t.Errorf("assign(%s) = %s, want %s", unit, got, want)
		}
	}
}

func TestAssignmentIsSticky(t *testing.T) {
	for i := 0; i < 500; i++ {
		unit := "user-" + string(rune(i))
		if Assign(unit, "exp", parityVariants) != Assign(unit, "exp", parityVariants) {
			t.Fatalf("assignment not deterministic for %s", unit)
		}
	}
}

func TestAllocationApproximatelyRespected(t *testing.T) {
	const total = 20000
	control := 0
	for i := 0; i < total; i++ {
		unit := "user-" + itoa(i)
		if Assign(unit, "parity", parityVariants) == "control" {
			control++
		}
	}
	share := float64(control) / float64(total)
	if math.Abs(share-0.30) > 0.02 {
		t.Errorf("control share %.3f deviates from 0.30", share)
	}
}

func itoa(n int) string {
	if n == 0 {
		return "0"
	}
	digits := []byte{}
	for n > 0 {
		digits = append([]byte{byte('0' + n%10)}, digits...)
		n /= 10
	}
	return string(digits)
}
