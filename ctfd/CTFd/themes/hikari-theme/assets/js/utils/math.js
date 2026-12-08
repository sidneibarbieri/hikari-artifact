export function cumulativeSum(arr) {
  let result = arr.concat();
  for (let i = 0; i < arr.length; i++) {
    result[i] = arr.slice(0, i + 1).reduce(function (p, i) {
      return p + i;
    });
  }
  return result;
}

export function percentual(parte, total) {
  if (total === 0) {
    return "0.00";
  }
  return ((parte / total) * 100).toFixed(2);
}
