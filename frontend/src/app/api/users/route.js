import { NextResponse } from "next/server"
import User from "@/models/User"
import { accessErrorResponse, requireUser } from "@/lib/access"

// Previously listed every user to any employer. Now returns only the caller's own record.
export async function GET() {
  try {
    const me = await requireUser()
    const user = await User.findById(me.id).select("-password").lean()
    return NextResponse.json({ users: user ? [user] : [] })
  } catch (err) {
    return accessErrorResponse(err)
  }
}
