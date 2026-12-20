const { getUserById } = require("./repository");

async function requireAdmin(req, res, next) {
  const user = getUserById(req.session.userId);
  if (!user.isAdmin) {
    return res.status(403).send("forbidden");
  }
  next();
}

module.exports = { requireAdmin };
