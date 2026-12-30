var p = typeof print === "function" ? print : console.log;
p("start");
/(a+)+b/.test("a".repeat(100));
p("not reached");
