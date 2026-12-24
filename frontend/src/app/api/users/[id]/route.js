import { NextResponse } from "next/server"
import User from "@/models/User"
import { AccessError, accessErrorResponse, requireUser } from "@/lib/access"

// Self-service only: users may read and update their own basic profile. Role and email changes
// and deletion by other users (previously allowed for any employer) are not permitted.
async function self(params) {
  const { id } = await params
  const me = await requireUser()
  if (String(me.id) !== String(id)) throw new AccessError("Not allowed", 403)
  return id
}

export async function GET(request, { params }) {
  try {
    const id = await self(params)
    const user = await User.findById(id).select("-password").lean()
    if (!user) return NextResponse.json({ error: "User not found" }, { status: 404 })
    return NextResponse.json({ user })
  } catch (err) {
    return accessErrorResponse(err)
  }
}

export async function PUT(request, { params }) {
  try {
    const id = await self(params)
    const data = await request.json()
    const update = {}
    if (typeof data.name === "string" && data.name.trim()) update.name = data.name.trim().slice(0, 120)
    if (typeof data.phoneNumber === "string") update.phoneNumber = data.phoneNumber.slice(0, 30)
    if (typeof data.profile?.bio === "string") update["profile.bio"] = data.profile.bio.slice(0, 2000)
    const user = await User.findByIdAndUpdate(id, { $set: update }, { new: true }).select("-password").lean()
    return NextResponse.json({ user })
  } catch (err) {
    return accessErrorResponse(err)
  }
}
