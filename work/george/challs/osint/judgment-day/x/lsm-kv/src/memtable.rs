use std::collections::BTreeMap;

/// Value::None is a tombstone.
pub type Value = Option<Vec<u8>>;

/// A key and its value, as stored in SSTables and compaction runs.
pub type Entry = (Vec<u8>, Value);

#[derive(Default)]
pub struct MemTable {
    map: BTreeMap<Vec<u8>, Value>,
    bytes: usize,
}

impl MemTable {
    pub fn put(&mut self, k: Vec<u8>, v: Value) {
        self.bytes += k.len() + v.as_ref().map_or(0, |x| x.len());
        self.map.insert(k, v);
    }
    pub fn get(&self, k: &[u8]) -> Option<&Value> {
        self.map.get(k)
    }
    pub fn size(&self) -> usize {
        self.bytes
    }
    pub fn iter(&self) -> impl Iterator<Item = (&Vec<u8>, &Value)> {
        self.map.iter()
    }
}
