chainOfTests.then(function () { }).then(function () { }).then(function () {
  print("@R " + results.pass + " " + results.fail.length + " " + pending);
  results.fail.slice(0, 40).forEach(function (f) { print("@F " + f.replace(/\n/g, " ")); });
});
