//! Task 0587 prototype (b): `importer/tube_mesh.rings` in Rust – the same greedy search and the same sums as the
//! NumPy code, one pass over the points per check, no temporary arrays, and Python's lock let go while it runs.
use numpy::{PyReadonlyArray3, PyUntypedArrayMethods};
use pyo3::prelude::*;

const NEAR: [isize; 4] = [-2, -1, 0, 1];

struct Rows<'a> {
    p: &'a [f64],
    n: usize,
}

impl<'a> Rows<'a> {
    #[inline]
    fn at(&self, r: usize, k: usize) -> [f64; 3] {
        let o = (r * self.n + k) * 3;
        [self.p[o], self.p[o + 1], self.p[o + 2]]
    }
    fn centre(&self, r: usize) -> [f64; 3] {
        let mut c = [0.0; 3];
        for k in 0..self.n {
            let v = self.at(r, k);
            for x in 0..3 {
                c[x] += v[x];
            }
        }
        let n = self.n as f64;
        [c[0] / n, c[1] / n, c[2] / n]
    }
}

#[inline]
fn dot(a: &[f64; 3], b: &[f64; 3]) -> f64 {
    a[0] * b[0] + a[1] * b[1] + a[2] * b[2]
}

#[inline]
fn sub(a: &[f64; 3], b: &[f64; 3]) -> [f64; 3] {
    [a[0] - b[0], a[1] - b[1], a[2] - b[2]]
}

/// Do the rows between i and j lie within `gap` of the tube blended from rows i and j (square to the tube)?
fn fits(rw: &Rows, centres: &[[f64; 3]], i: usize, j: usize, gap: f64, q: &mut Vec<[f64; 3]>) -> bool {
    if j - i < 2 {
        return true;
    }
    let n = rw.n;
    let mut ax = sub(&centres[j], &centres[i]);
    let ln = dot(&ax, &ax).sqrt();
    let square = ln > 0.0;
    if square {
        ax = [ax[0] / ln, ax[1] / ln, ax[2] / ln];
    }
    let flat = |v: [f64; 3]| -> [f64; 3] {
        if square {
            let s = dot(&v, &ax);
            [v[0] - s * ax[0], v[1] - s * ax[1], v[2] - s * ax[2]]
        } else {
            v
        }
    };
    let span = (j - i) as f64;
    q.resize(n, [0.0; 3]);
    for r in (i + 1)..j {
        let t = (r - i) as f64 / span;
        for k in 0..n {
            let a = rw.at(i, k);
            let b = rw.at(j, k);
            q[k] = flat([a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1]), a[2] + t * (b[2] - a[2])]);
        }
        for k in 0..n {
            let m = flat(rw.at(r, k));
            let mut best = f64::INFINITY;
            for o in NEAR {
                let k0 = ((k as isize + o).rem_euclid(n as isize)) as usize;
                let k1 = (k0 + 1) % n;
                let s0 = q[k0];
                let seg = sub(&q[k1], &s0);
                let mut ll = dot(&seg, &seg);
                if ll == 0.0 {
                    ll = 1.0;
                }
                let d0 = sub(&m, &s0);
                let u = (dot(&d0, &seg) / ll).clamp(0.0, 1.0);
                let e = [d0[0] - u * seg[0], d0[1] - u * seg[1], d0[2] - u * seg[2]];
                let dist = dot(&e, &e).sqrt();
                if dist < best {
                    best = dist;
                }
            }
            if best > gap {
                return false; // one point out is enough
            }
        }
    }
    true
}

fn rings_impl(rw: &Rows, d: usize, gap: f64) -> Vec<usize> {
    if d <= 2 {
        return (0..d).collect();
    }
    let centres: Vec<[f64; 3]> = (0..d).map(|r| rw.centre(r)).collect();
    let mut q = Vec::with_capacity(rw.n);
    let mut keep = vec![0usize];
    let mut i = 0usize;
    while i < d - 1 {
        let mut step = 1usize;
        while i + step * 2 <= d - 1 && fits(rw, &centres, i, i + step * 2, gap, &mut q) {
            step *= 2;
        }
        let (mut lo, mut hi) = (i + step, (i + step * 2).min(d - 1));
        if hi == d - 1 && fits(rw, &centres, i, hi, gap, &mut q) {
            lo = hi;
        } else {
            while hi - lo > 1 {
                let m = (lo + hi) / 2;
                if fits(rw, &centres, i, m, gap, &mut q) {
                    lo = m;
                } else {
                    hi = m;
                }
            }
        }
        keep.push(lo);
        i = lo;
    }
    keep
}

/// rings(rows (D, n, 3) float64, gap_mm) -> list of kept row numbers (as tube_mesh.rings).
#[pyfunction]
fn rings(py: Python<'_>, rows: PyReadonlyArray3<f64>, gap_mm: f64) -> PyResult<Vec<usize>> {
    let sh = rows.shape();
    let (d, n) = (sh[0], sh[1]);
    if sh[2] != 3 {
        return Err(pyo3::exceptions::PyValueError::new_err("rows must be (D, n, 3)"));
    }
    let p = rows.as_slice().map_err(|_| pyo3::exceptions::PyValueError::new_err("rows must be C-contiguous"))?;
    let rw = Rows { p, n };
    Ok(py.allow_threads(|| rings_impl(&rw, d, gap_mm)))
}

/// Task 0587: a deliberate fault (an index past the end), to see what a bug in Rust does inside Blender.
#[pyfunction]
fn fault(n: usize) -> usize {
    let v = vec![1usize; 3];
    v[n]
}

#[pymodule]
fn fr_fast(m: &Bound<'_, PyModule>) -> PyResult<()> {
    m.add_function(wrap_pyfunction!(rings, m)?)?;
    m.add_function(wrap_pyfunction!(fault, m)?)?;
    Ok(())
}
