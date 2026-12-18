# lsm-kv

toy LSM-tree key-value store in rust. I wrote it to actually understand what leveldb/rocksdb
are doing instead of just reading about it. not meant for production, obviously.

## what's in it

- WAL with a crc32 per record + fdatasync. replay stops at the first torn/corrupt record
- memtable is just a BTreeMap
- sstables: sorted entries, a sparse index (every 16th key), footer with the index offset
- bloom filter per table, 10 bits/key
- compaction merges everything down and drops tombstones at the bottom level
- `Db` glues it together (put / get / delete / flush / compact)

```rust
let mut db = lsm_kv::Db::open("data")?;
db.put(b"user:42", b"dave")?;
db.get(b"user:42")?; // Some(b"dave")
```

## numbers

`cargo bench` on my laptop (nvme, 16 byte keys, 100 byte values):

- ~310k writes/s with group commit (64 records per fsync)
- ~540k random reads/s, warm cache
- bloom filters make miss-heavy reads ~2.1x faster

one machine, take with salt.

## todo

- background compaction (right now you call `compact()` yourself)
- block cache, compression
- range scans

there was a nasty bug in the first compaction where deleted keys could come back.
fixed, and tests/compaction.rs has the case.
