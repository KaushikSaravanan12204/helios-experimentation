package com.helios.experimentation;

import java.util.List;
import java.util.Map;

public final class ParityCheck {

    private static final Map<String, Integer> EXPECTED_BUCKETS = Map.of(
        "u0", 1617, "u1", 551, "u2", 7957, "u3", 1630, "u4", 6058,
        "u5", 4994, "u6", 2726, "u7", 6028, "u8", 100, "u9", 956
    );

    private static final Map<String, String> EXPECTED_VARIANTS = Map.of(
        "u0", "control", "u2", "treatment_b", "u4", "treatment_a", "u8", "control"
    );

    private static final List<Assignment.Variant> VARIANTS = List.of(
        new Assignment.Variant("control", 3000),
        new Assignment.Variant("treatment_a", 3500),
        new Assignment.Variant("treatment_b", 3500)
    );

    public static void main(String[] args) {
        int failures = 0;
        for (Map.Entry<String, Integer> entry : EXPECTED_BUCKETS.entrySet()) {
            int actual = Assignment.bucketOf(entry.getKey(), "parity");
            if (actual != entry.getValue()) {
                System.out.println("bucket mismatch " + entry.getKey() + " got " + actual + " want " + entry.getValue());
                failures++;
            }
        }
        for (Map.Entry<String, String> entry : EXPECTED_VARIANTS.entrySet()) {
            String actual = Assignment.assign(entry.getKey(), "parity", VARIANTS);
            if (!actual.equals(entry.getValue())) {
                System.out.println("variant mismatch " + entry.getKey() + " got " + actual + " want " + entry.getValue());
                failures++;
            }
        }
        if (failures == 0) {
            System.out.println("java parity OK");
        } else {
            System.out.println("java parity FAILED: " + failures);
            System.exit(1);
        }
    }
}
