package com.helios.experimentation;

import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.util.List;

public final class Assignment {

    public static final int BUCKETS = 10000;

    public record Variant(String name, int weightBps) {}

    private Assignment() {
    }

    public static int bucketOf(String unitId, String salt) {
        byte[] digest = sha256(salt + ":" + unitId);
        long value = 0L;
        for (int i = 0; i < 8; i++) {
            value = (value << 8) | (digest[i] & 0xFFL);
        }
        return (int) Long.remainderUnsigned(value, BUCKETS);
    }

    public static String assign(String unitId, String salt, List<Variant> variants) {
        int bucket = bucketOf(unitId, salt);
        int cumulative = 0;
        for (Variant variant : variants) {
            cumulative += variant.weightBps();
            if (bucket < cumulative) {
                return variant.name();
            }
        }
        return variants.get(variants.size() - 1).name();
    }

    private static byte[] sha256(String input) {
        try {
            return MessageDigest.getInstance("SHA-256").digest(input.getBytes(StandardCharsets.UTF_8));
        } catch (NoSuchAlgorithmException exception) {
            throw new IllegalStateException(exception);
        }
    }
}
