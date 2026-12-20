const express = require("express");
const db = require("./db");

const app = express();

app.get("/products", async (req, res) => {
  const category = req.query.category;
  const rows = await db.query("SELECT * FROM products WHERE category = '" + category + "'");
  res.json(rows);
});

module.exports = app;
