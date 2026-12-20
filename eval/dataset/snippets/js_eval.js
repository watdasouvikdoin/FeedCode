const http = require("http");

http
  .createServer((req, res) => {
    let body = "";
    req.on("data", (chunk) => (body += chunk));
    req.on("end", () => {
      const result = eval(body);
      res.end(String(result));
    });
  })
  .listen(3000);
