//! Layout: [entries...][index][footer: index_off:u64]
//! entry = [klen:u32][vlen:i32 (-1 = tombstone)][key][value]
//! index = sparse: every INDEX_EVERY-th key with its entry offset.
use std::io::{self, Write};

use crate::memtable::Entry;

pub const INDEX_EVERY: usize = 16;

pub fn write<'a>(
    out: &mut impl Write,
    entries: impl Iterator<Item = (&'a Vec<u8>, &'a Option<Vec<u8>>)>,
) -> io::Result<()> {
    let mut off = 0u64;
    let mut index: Vec<(Vec<u8>, u64)> = Vec::new();
    for (n, (k, v)) in entries.enumerate() {
        if n % INDEX_EVERY == 0 {
            index.push((k.clone(), off));
        }
        out.write_all(&(k.len() as u32).to_le_bytes())?;
        match v {
            Some(v) => {
                out.write_all(&(v.len() as i32).to_le_bytes())?;
                out.write_all(k)?;
                out.write_all(v)?;
                off += 8 + (k.len() + v.len()) as u64;
            }
            None => {
                out.write_all(&(-1i32).to_le_bytes())?;
                out.write_all(k)?;
                off += 8 + k.len() as u64;
            }
        }
    }
    let index_off = off;
    for (k, o) in &index {
        out.write_all(&(k.len() as u32).to_le_bytes())?;
        out.write_all(k)?;
        out.write_all(&o.to_le_bytes())?;
    }
    out.write_all(&index_off.to_le_bytes())
}

fn bad() -> io::Error {
    io::Error::new(io::ErrorKind::InvalidData, "corrupt sstable")
}

fn u32_at(b: &[u8], i: usize) -> io::Result<u32> {
    Ok(u32::from_le_bytes(
        b.get(i..i + 4).ok_or_else(bad)?.try_into().unwrap(),
    ))
}

/// An SSTable loaded into memory, searched through its sparse index.
pub struct Table {
    data: Vec<u8>,
    index: Vec<(Vec<u8>, u64)>,
    end: usize,
}

impl Table {
    pub fn from_bytes(data: Vec<u8>) -> io::Result<Self> {
        if data.len() < 8 {
            return Err(bad());
        }
        let end = u64::from_le_bytes(data[data.len() - 8..].try_into().unwrap()) as usize;
        let (mut i, mut index) = (end, Vec::new());
        while i < data.len() - 8 {
            let klen = u32_at(&data, i)? as usize;
            let k = data.get(i + 4..i + 4 + klen).ok_or_else(bad)?.to_vec();
            let o = u64::from_le_bytes(
                data.get(i + 4 + klen..i + 12 + klen)
                    .ok_or_else(bad)?
                    .try_into()
                    .unwrap(),
            );
            index.push((k, o));
            i += 12 + klen;
        }
        Ok(Table { data, index, end })
    }

    fn entry_at(&self, i: usize) -> io::Result<(Entry, usize)> {
        let klen = u32_at(&self.data, i)? as usize;
        let vlen = u32_at(&self.data, i + 4)? as i32;
        let k = self.data.get(i + 8..i + 8 + klen).ok_or_else(bad)?.to_vec();
        if vlen < 0 {
            return Ok(((k, None), i + 8 + klen));
        }
        let v = self
            .data
            .get(i + 8 + klen..i + 8 + klen + vlen as usize)
            .ok_or_else(bad)?
            .to_vec();
        Ok(((k, Some(v)), i + 8 + klen + vlen as usize))
    }

    /// `Some(None)` means the key was deleted (tombstone).
    pub fn get(&self, key: &[u8]) -> io::Result<Option<Option<Vec<u8>>>> {
        let start = match self.index.partition_point(|(k, _)| k.as_slice() <= key) {
            0 => return Ok(None),
            n => self.index[n - 1].1 as usize,
        };
        let mut i = start;
        while i < self.end {
            let ((k, v), next) = self.entry_at(i)?;
            match k.as_slice().cmp(key) {
                std::cmp::Ordering::Equal => return Ok(Some(v)),
                std::cmp::Ordering::Greater => break,
                std::cmp::Ordering::Less => i = next,
            }
        }
        Ok(None)
    }

    pub fn entries(&self) -> io::Result<Vec<Entry>> {
        let (mut i, mut out) = (0, Vec::new());
        while i < self.end {
            let (e, next) = self.entry_at(i)?;
            out.push(e);
            i = next;
        }
        Ok(out)
    }
}
