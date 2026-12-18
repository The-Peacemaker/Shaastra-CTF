use std::cmp::Reverse;
use std::collections::BinaryHeap;

use crate::memtable::Entry;

/// K-way merge of sorted runs. Newer runs (lower index) shadow older ones.
/// Tombstones are dropped only when merging into the bottom level.
pub fn merge(runs: Vec<Vec<Entry>>, bottom: bool) -> Vec<Entry> {
    let mut heap = BinaryHeap::new();
    for (age, run) in runs.iter().enumerate() {
        if let Some((k, _)) = run.first() {
            heap.push(Reverse((k.clone(), age, 0usize)));
        }
    }
    let mut out = Vec::new();
    let mut last: Option<Vec<u8>> = None;
    while let Some(Reverse((k, age, i))) = heap.pop() {
        if i + 1 < runs[age].len() {
            heap.push(Reverse((runs[age][i + 1].0.clone(), age, i + 1)));
        }
        // the heap yields equal keys newest-first: only the first one counts
        if last.as_ref() == Some(&k) {
            continue;
        }
        last = Some(k.clone());
        let v = runs[age][i].1.clone();
        if !(bottom && v.is_none()) {
            out.push((k, v));
        }
    }
    out
}
