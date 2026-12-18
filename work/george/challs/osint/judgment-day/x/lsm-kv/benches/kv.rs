use criterion::{criterion_group, criterion_main, BatchSize, Criterion};
use lsm_kv::{wal::Wal, Db};

fn bench(c: &mut Criterion) {
    let dir = std::env::temp_dir().join("lsm-kv-bench");
    let _ = std::fs::remove_dir_all(&dir);
    let mut db = Db::open(&dir).unwrap();
    let val = [7u8; 100];
    for i in 0..100_000u64 {
        db.put(format!("{i:016}").as_bytes(), &val).unwrap();
    }
    db.flush().unwrap();

    c.bench_function("wal_append_batch_64", |b| {
        let p = dir.join("bench.wal");
        let mut w = Wal::open(p.to_str().unwrap()).unwrap();
        let recs: Vec<Vec<u8>> = (0..64).map(|_| vec![1u8; 116]).collect();
        let refs: Vec<&[u8]> = recs.iter().map(|r| r.as_slice()).collect();
        b.iter(|| w.append_batch(&refs).unwrap());
    });
    c.bench_function("get_hit", |b| {
        let mut i = 0u64;
        b.iter(|| {
            i = (i + 7919) % 100_000;
            db.get(format!("{i:016}").as_bytes()).unwrap()
        })
    });
    c.bench_function("get_miss", |b| {
        b.iter_batched(
            || format!("x{:015}", rand_key()),
            |k| db.get(k.as_bytes()).unwrap(),
            BatchSize::SmallInput,
        )
    });
}

fn rand_key() -> u64 {
    use std::time::{SystemTime, UNIX_EPOCH};
    SystemTime::now()
        .duration_since(UNIX_EPOCH)
        .unwrap()
        .subsec_nanos() as u64
}

criterion_group!(benches, bench);
criterion_main!(benches);
