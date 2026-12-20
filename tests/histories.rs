// Independent event-log oracle for one fixed policy, tick 0 and valid binding.
include!("../build/approval.rs");

fn visit(log: &mut Vec<(u64, u64)>, state: [u64; 4], remaining: u32) -> usize {
    if remaining == 0 {
        return 1;
    }
    let [a, b, closed, last] = state;
    let mut total = 0;
    for actor in 1..=4 {
        for kind in 1..=3 {
            let (x, y, reason, stamp, status) =
                step(7, 42, 1, 2, 3, 1, a, b, closed, last, 7, 42, actor, 0, kind);
            let final_event = log.iter().any(|&(_, k)| k != 1);
            let expected = match (actor, kind) {
                _ if final_event => 0,
                (2 | 3, 1) if !log.contains(&(actor, 1)) => 1,
                (2 | 3, 2) => 2,
                (1, 3) if log.contains(&(2, 1)) && log.contains(&(3, 1)) => 3,
                _ => 0,
            };
            assert_eq!(status, expected, "log={log:?}, actor={actor}, kind={kind}");
            if status != 0 {
                log.push((actor, kind));
            }
            total += visit(log, [x, y, reason, stamp], remaining - 1);
            if status != 0 {
                log.pop();
            }
        }
    }
    total
}

fn main() {
    let count = visit(&mut Vec::new(), [0; 4], 5);
    assert_eq!(count, 12usize.pow(5));
    println!("{count} five-event histories matched the event log");
}
