package assign

import (
	"crypto/sha256"
	"encoding/binary"
)

const Buckets = 10000

type Variant struct {
	Name      string `json:"name"`
	WeightBps int    `json:"weight_bps"`
}

func BucketOf(unitID, salt string) int {
	sum := sha256.Sum256([]byte(salt + ":" + unitID))
	value := binary.BigEndian.Uint64(sum[:8])
	return int(value % Buckets)
}

func Assign(unitID, salt string, variants []Variant) string {
	bucket := BucketOf(unitID, salt)
	cumulative := 0
	for _, variant := range variants {
		cumulative += variant.WeightBps
		if bucket < cumulative {
			return variant.Name
		}
	}
	return variants[len(variants)-1].Name
}
