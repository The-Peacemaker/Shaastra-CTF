use lsm_kv::wal::Wal;
use std::io::Write;

#[test]
fn torn_tail_is_ignored() {
    let p = std::env::temp_dir().join("torn.wal");
    let _ = std::fs::remove_file(&p);
    let mut w = Wal::open(p.to_str().unwrap()).unwrap();
    w.append(b"alpha").unwrap();
    w.append(b"beta").unwrap();
    std::fs::OpenOptions::new()
        .append(true)
        .open(&p)
        .unwrap()
        .write_all(&[9, 0, 0])
        .unwrap();
    assert_eq!(
        Wal::replay(p.to_str().unwrap()).unwrap(),
        vec![b"alpha".to_vec(), b"beta".to_vec()]
    );
}

#[test]
fn bit_flip_stops_replay() {
    let p = std::env::temp_dir().join("flip.wal");
    let _ = std::fs::remove_file(&p);
    let mut w = Wal::open(p.to_str().unwrap()).unwrap();
    w.append(b"alpha").unwrap();
    w.append(b"beta").unwrap();
    let mut bytes = std::fs::read(&p).unwrap();
    let last = bytes.len() - 1;
    bytes[last] ^= 0x01; // flip a bit in "beta"
    std::fs::write(&p, &bytes).unwrap();
    assert_eq!(
        Wal::replay(p.to_str().unwrap()).unwrap(),
        vec![b"alpha".to_vec()]
    );
}
