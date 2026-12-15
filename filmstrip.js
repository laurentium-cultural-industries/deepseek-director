function filmstrip(frames, pins, slots) {
  // Snapping more than one cue to a frame must not create unreachable slots.
  const a = [...new Set(frames.filter(Number.isSafeInteger))].sort((x,y) => x-y);
  const k = Math.min(a.length, Math.floor(slots));
  if (!(k > 0)) return [];
  if (k === 1 || k === a.length) return a.slice(0,k);

  function nearest(t, lo=0, hi=a.length-1) {
    while (lo < hi) {
      const mid = lo + Math.floor((hi-lo)/2);
      if (a[mid] < t) lo = mid+1;
      else hi = mid;
    }
    return lo && t-a[lo-1] <= a[lo]-t ? lo-1 : lo;
  }
  const chosen = new Set([0, a.length-1]);
  for (const pin of pins) {
    if (chosen.size === k) break;
    if (Number.isFinite(pin)) chosen.add(nearest(pin));
  }

  // Within a gap, the available frame closest to its midpoint wins.
  // Keep a heap of these winners. A new pick splits just one gap.
  const heap = [];
  const better = (x,y) => x.d > y.d || (x.d === y.d && x.i < y.i);
  function add(l,r) {
    if (r-l < 2) return;
    const mid = a[l] + (a[r]-a[l])/2;
    const i = Math.max(l+1,nearest(mid,l+1,r-1));
    const x = {i,l,r,d:Math.min(a[i]-a[l],a[r]-a[i])};
    let j=heap.length;
    while (j && better(x,heap[(j-1)>>1])) {
      heap[j] = heap[(j-1)>>1];
      j = (j-1)>>1;
    }
    heap[j]=x;
  }
  function take() {
    const first = heap[0], x=heap.pop();
    if (heap.length) {
      let j=0;
      while (2*j+1 < heap.length) {
        let q=2*j+1;
        if (q+1 < heap.length && better(heap[q+1],heap[q])) ++q;
        if (!better(heap[q],x)) break;
        heap[j]=heap[q]; j=q;
      }
      heap[j]=x;
    }
    return first;
  }
  const anchors=[...chosen].sort((x,y)=>x-y);
  for(let p=1;p<anchors.length;p++) add(anchors[p-1],anchors[p]);
  while(chosen.size < k && heap.length) {
    const {l,i,r}=take();
    chosen.add(i);
    add(l,i); add(i,r);
  }
  return [...chosen].sort((x,y)=>x-y).map(i=>a[i]);
}
