//! The store itself: WAL + memtable, flushed to immutable SSTables.
use std::fs;
use std::io;
use std::path::{Path, PathBuf};

use crate::bloom::Bloom;
use crate::compaction::merge;
use crate::memtable::{Entry, MemTable};
use crate::sstable::{self, Table};
use crate::wal::Wal;

pub const FLUSH_BYTES: usize = 4 << 20;

struct Run {
    table: Table,
    bloom: Bloom,
}

pub struct Db {
    dir: PathBuf,
    wal: Wal,
    mem: MemTable,
    runs: Vec<Run>, // newest first
    next_id: u64,
}

fn encode(k: &[u8], v: Option<&[u8]>) -> Vec<u8> {
    let mut b = Vec::with_capacity(8 + k.len() + v.map_or(0, |v| v.len()));
    b.extend_from_slice(&(k.len() as u32).to_le_bytes());
    b.extend_from_slice(&v.map_or(-1i32, |v| v.len() as i32).to_le_bytes());
    b.extend_from_slice(k);
    if let Some(v) = v {
        b.extend_from_slice(v);
    }
    b
}

fn decode(b: &[u8]) -> Option<Entry> {
    let klen = u32::from_le_bytes(b.get(..4)?.try_into().ok()?) as usize;
    let vlen = i32::from_le_bytes(b.get(4..8)?.try_into().ok()?);
    let k = b.get(8..8 + klen)?.to_vec();
    let v = if vlen < 0 {
        None
    } else {
        Some(b.get(8 + klen..8 + klen + vlen as usize)?.to_vec())
    };
    Some((k, v))
}

fn load(path: &Path) -> io::Result<Run> {
    let table = Table::from_bytes(fs::read(path)?)?;
    let entries = table.entries()?;
    let mut bloom = Bloom::new(entries.len().max(1));
    for (k, _) in &entries {
        bloom.add(k);
    }
    Ok(Run { table, bloom })
}

impl Db {
    pub fn open(dir: impl AsRef<Path>) -> io::Result<Self> {
        let dir = dir.as_ref().to_path_buf();
        fs::create_dir_all(&dir)?;
        let mut ids: Vec<u64> = fs::read_dir(&dir)?
            .filter_map(|e| {
                e.ok()?
                    .file_name()
                    .to_str()?
                    .strip_suffix(".sst")?
                    .parse()
                    .ok()
            })
            .collect();
        ids.sort_unstable_by(|a, b| b.cmp(a));
        let runs = ids
            .iter()
            .map(|id| load(&dir.join(format!("{id:06}.sst"))))
            .collect::<io::Result<_>>()?;
        let wal_path = dir.join("db.wal");
        let mut mem = MemTable::default();
        for rec in Wal::replay(wal_path.to_str().unwrap())? {
            if let Some((k, v)) = decode(&rec) {
                mem.put(k, v);
            }
        }
        let wal = Wal::open(wal_path.to_str().unwrap())?;
        Ok(Db {
            dir,
            wal,
            mem,
            runs,
            next_id: ids.first().map_or(1, |m| m + 1),
        })
    }

    pub fn put(&mut self, k: &[u8], v: &[u8]) -> io::Result<()> {
        self.write(k, Some(v))
    }

    pub fn delete(&mut self, k: &[u8]) -> io::Result<()> {
        self.write(k, None)
    }

    fn write(&mut self, k: &[u8], v: Option<&[u8]>) -> io::Result<()> {
        self.wal.append(&encode(k, v))?;
        self.mem.put(k.to_vec(), v.map(|v| v.to_vec()));
        if self.mem.size() >= FLUSH_BYTES {
            self.flush()?;
        }
        Ok(())
    }

    pub fn get(&self, k: &[u8]) -> io::Result<Option<Vec<u8>>> {
        if let Some(v) = self.mem.get(k) {
            return Ok(v.clone());
        }
        for run in &self.runs {
            if !run.bloom.may_contain(k) {
                continue;
            }
            if let Some(v) = run.table.get(k)? {
                return Ok(v);
            }
        }
        Ok(None)
    }

    /// Write the memtable out as a new SSTable and reset the WAL.
    pub fn flush(&mut self) -> io::Result<()> {
        if self.mem.size() == 0 {
            return Ok(());
        }
        let path = self.dir.join(format!("{:06}.sst", self.next_id));
        let tmp = path.with_extension("tmp");
        let mut buf = Vec::new();
        sstable::write(&mut buf, self.mem.iter())?;
        fs::write(&tmp, &buf)?;
        fs::File::open(&tmp)?.sync_all()?;
        fs::rename(&tmp, &path)?;
        self.runs.insert(0, load(&path)?);
        self.next_id += 1;
        self.mem = MemTable::default();
        self.wal.truncate()
    }

    /// Merge every run into one bottom-level table, dropping shadowed values and tombstones.
    pub fn compact(&mut self) -> io::Result<()> {
        self.flush()?;
        if self.runs.len() < 2 {
            return Ok(());
        }
        let runs = self
            .runs
            .iter()
            .map(|r| r.table.entries())
            .collect::<io::Result<Vec<_>>>()?;
        let merged = merge(runs, true);
        let path = self.dir.join(format!("{:06}.sst", self.next_id));
        let mut buf = Vec::new();
        sstable::write(&mut buf, merged.iter().map(|(k, v)| (k, v)))?;
        fs::write(&path, &buf)?;
        fs::File::open(&path)?.sync_all()?;
        for entry in fs::read_dir(&self.dir)? {
            let p = entry?.path();
            if p != path && p.extension().is_some_and(|e| e == "sst") {
                fs::remove_file(p)?;
            }
        }
        self.runs = vec![load(&path)?];
        self.next_id += 1;
        Ok(())
    }
}
