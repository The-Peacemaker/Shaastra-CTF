pub struct Bloom {
    bits: Vec<u8>,
    k: u32,
}

fn h(key: &[u8], seed: u32) -> u64 {
    let mut x = 0xcbf29ce484222325u64 ^ seed as u64;
    for b in key {
        x ^= *b as u64;
        x = x.wrapping_mul(0x100000001b3);
    }
    x
}

impl Bloom {
    pub fn new(n: usize) -> Self {
        Bloom {
            bits: vec![0; (n * 10).div_ceil(8) + 1],
            k: 7,
        }
    }
    pub fn add(&mut self, key: &[u8]) {
        let m = self.bits.len() as u64 * 8;
        for i in 0..self.k {
            let p = h(key, i) % m;
            self.bits[(p / 8) as usize] |= 1 << (p % 8);
        }
    }
    pub fn may_contain(&self, key: &[u8]) -> bool {
        let m = self.bits.len() as u64 * 8;
        (0..self.k).all(|i| {
            let p = h(key, i) % m;
            self.bits[(p / 8) as usize] & (1 << (p % 8)) != 0
        })
    }
}
