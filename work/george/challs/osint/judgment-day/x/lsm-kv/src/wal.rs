use std::fs::{File, OpenOptions};
use std::io::{self, Read, Write};

pub struct Wal {
    f: File,
}

impl Wal {
    pub fn open(path: &str) -> io::Result<Self> {
        Ok(Wal {
            f: OpenOptions::new()
                .create(true)
                .append(true)
                .read(true)
                .open(path)?,
        })
    }

    fn frame(buf: &mut Vec<u8>, payload: &[u8]) {
        buf.extend_from_slice(&(payload.len() as u32).to_le_bytes());
        buf.extend_from_slice(&crc32fast::hash(payload).to_le_bytes());
        buf.extend_from_slice(payload);
    }

    /// Record = [len:u32][crc:u32][payload], synced before returning.
    pub fn append(&mut self, payload: &[u8]) -> io::Result<()> {
        self.append_batch(&[payload])
    }

    /// Group commit: one write and one fdatasync for the whole batch.
    pub fn append_batch(&mut self, payloads: &[&[u8]]) -> io::Result<()> {
        let mut buf = Vec::new();
        for p in payloads {
            Self::frame(&mut buf, p);
        }
        self.f.write_all(&buf)?;
        self.f.sync_data()
    }

    pub fn truncate(&mut self) -> io::Result<()> {
        self.f.set_len(0)?;
        self.f.sync_all()
    }

    /// Replay until the first torn or corrupt record.
    pub fn replay(path: &str) -> io::Result<Vec<Vec<u8>>> {
        let mut buf = Vec::new();
        match File::open(path) {
            Ok(mut f) => f.read_to_end(&mut buf)?,
            Err(e) if e.kind() == io::ErrorKind::NotFound => return Ok(Vec::new()),
            Err(e) => return Err(e),
        };
        let (mut i, mut out) = (0usize, Vec::new());
        while i + 8 <= buf.len() {
            let len = u32::from_le_bytes(buf[i..i + 4].try_into().unwrap()) as usize;
            let crc = u32::from_le_bytes(buf[i + 4..i + 8].try_into().unwrap());
            if i + 8 + len > buf.len() || crc32fast::hash(&buf[i + 8..i + 8 + len]) != crc {
                break;
            }
            out.push(buf[i + 8..i + 8 + len].to_vec());
            i += 8 + len;
        }
        Ok(out)
    }
}
