//! Shared deterministic input generators for property-style tests (issue #1400).
//!
//! Pure `core` arithmetic: no `soroban-sdk` types, so any contract's tests (score,
//! aggregator, reference-provider) draw "valid" domain values from one definition.
//! The xorshift64 sequence is bit-identical to the copies this replaced, so every
//! migrated test explores exactly the same cases as before.

/// Valid score range, inclusive.
pub const SCORE_MIN: u32 = 0;
pub const SCORE_MAX: u32 = 100;
/// Valid confidence range, inclusive (same domain as scores).
pub const CONFIDENCE_MAX: u32 = 100;
/// Aggregation weight range, inclusive.
pub const WEIGHT_MIN: u32 = 1;
pub const WEIGHT_MAX: u32 = 10;

/// Deterministic xorshift64 PRNG. The seed must be non-zero.
pub struct Xorshift64(pub u64);

impl Xorshift64 {
    pub fn next(&mut self) -> u64 {
        let mut x = self.0;
        x ^= x << 13;
        x ^= x >> 7;
        x ^= x << 17;
        self.0 = x;
        x
    }

    /// Value in `[lo, hi]` inclusive.
    pub fn range(&mut self, lo: u64, hi: u64) -> u64 {
        lo + self.next() % (hi - lo + 1)
    }

    /// Value in `[lo, hi]` inclusive (u32 domain; same draw as `range`).
    pub fn range_u32(&mut self, lo: u32, hi: u32) -> u32 {
        lo + (self.next() % (hi - lo + 1) as u64) as u32
    }

    /// Valid score in `[SCORE_MIN, SCORE_MAX]`; boundaries 0 and 100 are reachable.
    pub fn score(&mut self) -> u32 {
        self.range(SCORE_MIN as u64, SCORE_MAX as u64) as u32
    }

    /// Valid confidence in `[0, CONFIDENCE_MAX]`.
    pub fn confidence(&mut self) -> u32 {
        self.range(0, CONFIDENCE_MAX as u64) as u32
    }

    /// Valid aggregation weight in `[WEIGHT_MIN, WEIGHT_MAX]`.
    pub fn weight(&mut self) -> u32 {
        self.range(WEIGHT_MIN as u64, WEIGHT_MAX as u64) as u32
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    /// Pins the sequence so a change to the generator (which would silently alter
    /// coverage of every migrated suite) fails loudly.
    #[test]
    fn sequence_is_stable() {
        let mut r = Xorshift64(0x1234_5678_ABCD_EF01);
        assert_eq!(
            [r.next(), r.next(), r.next()],
            [0xf2c49d843d3f949f, 0x8599e271d0df2c76, 0x5711b5ac7e674fae]
        );
    }

    #[test]
    fn bounds_and_boundaries_reachable() {
        let mut r = Xorshift64(0xDEAD_BEEF_CAFE_BABE);
        let (mut seen_min, mut seen_max) = (false, false);
        for _ in 0..10_000 {
            let s = r.score();
            assert!(s <= SCORE_MAX);
            seen_min |= s == SCORE_MIN;
            seen_max |= s == SCORE_MAX;
            assert!((WEIGHT_MIN..=WEIGHT_MAX).contains(&r.weight()));
            assert!(r.confidence() <= CONFIDENCE_MAX);
        }
        assert!(seen_min && seen_max);
    }

    #[test]
    fn u32_and_u64_ranges_draw_identically() {
        let (mut a, mut b) = (Xorshift64(7), Xorshift64(7));
        for _ in 0..1000 {
            assert_eq!(a.range(3, 50) as u32, b.range_u32(3, 50));
        }
    }
}
