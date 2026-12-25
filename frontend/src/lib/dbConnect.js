import mongoose from "mongoose"

// Cached across hot reloads and route invocations. Never log the URI (it may contain credentials).
const cached = globalThis.__hirexMongoose || (globalThis.__hirexMongoose = { conn: null, promise: null })

export default async function dbConnect() {
  if (cached.conn) return cached.conn
  if (!process.env.MONGODB_URI) {
    throw new Error("MONGODB_URI is not set. Copy frontend/.env.example to frontend/.env.local.")
  }
  if (!cached.promise) {
    cached.promise = mongoose
      .connect(process.env.MONGODB_URI, { serverSelectionTimeoutMS: 5000 })
      .then((m) => m)
      .catch((err) => {
        cached.promise = null // allow a retry on the next request instead of killing the server
        throw err
      })
  }
  cached.conn = await cached.promise
  return cached.conn
}
