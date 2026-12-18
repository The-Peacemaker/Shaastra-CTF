use lsm_kv::Db;

fn tmpdir(name: &str) -> std::path::PathBuf {
    let d = std::env::temp_dir().join(format!("lsm-kv-{name}-{}", std::process::id()));
    let _ = std::fs::remove_dir_all(&d);
    d
}

#[test]
fn put_get_delete_across_flushes() {
    let dir = tmpdir("basic");
    let mut db = Db::open(&dir).unwrap();
    db.put(b"a", b"1").unwrap();
    db.put(b"b", b"2").unwrap();
    db.flush().unwrap();
    db.put(b"a", b"3").unwrap();
    db.delete(b"b").unwrap();
    db.flush().unwrap();
    assert_eq!(db.get(b"a").unwrap(), Some(b"3".to_vec()));
    assert_eq!(db.get(b"b").unwrap(), None);
    assert_eq!(db.get(b"zz").unwrap(), None);
    db.compact().unwrap();
    assert_eq!(db.get(b"a").unwrap(), Some(b"3".to_vec()));
    assert_eq!(db.get(b"b").unwrap(), None);
}

#[test]
fn reopen_replays_wal_and_tables() {
    let dir = tmpdir("reopen");
    {
        let mut db = Db::open(&dir).unwrap();
        for i in 0..100u32 {
            db.put(format!("k{i:03}").as_bytes(), &i.to_le_bytes())
                .unwrap();
        }
        db.flush().unwrap();
        db.put(b"k007", b"unflushed").unwrap(); // only in the WAL
    }
    let db = Db::open(&dir).unwrap();
    assert_eq!(db.get(b"k007").unwrap(), Some(b"unflushed".to_vec()));
    assert_eq!(db.get(b"k042").unwrap(), Some(42u32.to_le_bytes().to_vec()));
}
