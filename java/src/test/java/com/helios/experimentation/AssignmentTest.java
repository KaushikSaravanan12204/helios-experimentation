package com.helios.experimentation;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.util.List;
import java.util.Map;
import org.junit.jupiter.api.Test;

class AssignmentTest {

    private static final List<Assignment.Variant> VARIANTS = List.of(
        new Assignment.Variant("control", 3000),
        new Assignment.Variant("treatment_a", 3500),
        new Assignment.Variant("treatment_b", 3500)
    );

    @Test
    void bucketsMatchCrossLanguageVectors() {
        Map<String, Integer> expected = Map.of(
            "u0", 1617, "u1", 551, "u2", 7957, "u3", 1630, "u4", 6058,
            "u5", 4994, "u6", 2726, "u7", 6028, "u8", 100, "u9", 956
        );
        expected.forEach((unit, bucket) -> assertEquals(bucket, Assignment.bucketOf(unit, "parity")));
    }

    @Test
    void variantsMatchCrossLanguageVectors() {
        assertEquals("control", Assignment.assign("u0", "parity", VARIANTS));
        assertEquals("treatment_b", Assignment.assign("u2", "parity", VARIANTS));
        assertEquals("treatment_a", Assignment.assign("u4", "parity", VARIANTS));
    }

    @Test
    void assignmentIsSticky() {
        for (int i = 0; i < 200; i++) {
            String unit = "user-" + i;
            assertEquals(Assignment.assign(unit, "exp", VARIANTS), Assignment.assign(unit, "exp", VARIANTS));
        }
    }

    @Test
    void allocationIsApproximatelyRespected() {
        int control = 0;
        int total = 20000;
        for (int i = 0; i < total; i++) {
            if (Assignment.assign("user-" + i, "parity", VARIANTS).equals("control")) {
                control++;
            }
        }
        assertTrue(Math.abs((double) control / total - 0.30) < 0.02);
    }
}
