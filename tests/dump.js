// Prints the JavaScript layout of each test case, for test_javascript_matches_python.
const fs = require("fs"), path = require("path");
const root = path.join(__dirname, "..");
const masar = require(path.join(root, "web", "masar.js"))(JSON.parse(fs.readFileSync(path.join(root, "fonts", "masar.json"), "utf8")));
const cases = JSON.parse(fs.readFileSync(0, "utf8"));
console.log(JSON.stringify(cases.map(([t, o]) => masar.layout(t, o))));
