use lsm_kv::compaction::merge;

#[test]
fn newest_run_wins() {
    let new = vec![(b"a".to_vec(), Some(b"2".to_vec()))];
    let old = vec![
        (b"a".to_vec(), Some(b"1".to_vec())),
        (b"b".to_vec(), Some(b"x".to_vec())),
    ];
    let out = merge(vec![new, old], false);
    assert_eq!(out[0].1, Some(b"2".to_vec()));
    assert_eq!(out.len(), 2);
}

#[test]
fn tombstones_gc_at_bottom() {
    let new = vec![(b"a".to_vec(), None)];
    let old = vec![(b"a".to_vec(), Some(b"1".to_vec()))];
    assert!(merge(vec![new, old], true).is_empty());
}
