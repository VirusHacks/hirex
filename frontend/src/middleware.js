import { getToken } from "next-auth/jwt"
import { NextResponse } from "next/server"

export async function middleware(request) {
  const path = request.nextUrl.pathname

  // Check if this is an API route
  const isApiRoute = path.startsWith("/api/")

  // Define public paths that don't require authentication
  const isPublicPath = path === "/signin" || path === "/signup" || path === "/"

  // Define protected API paths
  const isProtectedApiPath =
    path.startsWith("/api/ai") ||
    path.startsWith("/api/recommendations") ||
    path.startsWith("/api/users") ||
    path.startsWith("/api/jobs") ||
    path.startsWith("/api/applications") ||
    path.startsWith("/api/companies") ||
    path.startsWith("/api/users/profile")

  // Handle API routes differently
  if (isApiRoute) {
    // Identity headers are only ever set by this middleware; strip any client-supplied copies.
    const cleanHeaders = new Headers(request.headers)
    cleanHeaders.delete("x-user-id")
    cleanHeaders.delete("x-user-role")

    // Public read access to job listings (GET /api/jobs, GET /api/jobs/:id) for browsing.
    const isPublicJobRead = request.method === "GET" && /^\/api\/jobs(\/[a-f0-9]{24})?$/.test(path)

    // Skip middleware for non-protected API paths
    if (!isProtectedApiPath || isPublicJobRead) {
      return NextResponse.next({ request: { headers: cleanHeaders } })
    }

    // For API routes, first try to get the token from NextAuth
    const nextAuthToken = await getToken({
      req: request,
      secret: process.env.NEXTAUTH_SECRET,
    })

    if (nextAuthToken) {
      // Add the user ID and role to the request headers
      const requestHeaders = cleanHeaders
      requestHeaders.set("x-user-id", nextAuthToken.id || nextAuthToken.userId)
      requestHeaders.set("x-user-role", nextAuthToken.role)

      // Return the modified request
      return NextResponse.next({
        request: {
          headers: requestHeaders,
        },
      })
    }

    return NextResponse.json({ message: "User not authenticated", success: false }, { status: 401 })
  }

  // For page routes, use the existing NextAuth logic
  // Get the session token
  const token = await getToken({
    req: request,
    secret: process.env.NEXTAUTH_SECRET,
  })

  // Redirect logic for public paths
  if (isPublicPath && token) {
    // If user is already logged in and tries to access public path
    if (token.role === "employer") {
      return NextResponse.redirect(new URL("/admin", request.url))
    } else {
      return NextResponse.redirect(new URL("/dashboard", request.url))
    }
  }

  // Redirect logic for protected paths
  if (!isPublicPath && !token) {
    // If user is not logged in and tries to access protected path
    return NextResponse.redirect(new URL("/signin", request.url))
  }

  // Role-based access control
  if (path.startsWith("/admin") && token?.role !== "employer") {
    // If user is not an admin and tries to access admin path
    return NextResponse.redirect(new URL("/dashboard", request.url))
  }

  return NextResponse.next()
}

// Configure which paths Middleware will run on
export const config = {
  matcher: [
    // Page routes
    "/",
    "/signin",
    "/signup",
    "/dashboard/:path*",
    "/admin/:path*",
    "/profile/:path*",
    // API routes
    "/api/jobs/:path*",
    "/api/applications/:path*",
    "/api/companies/:path*",
    "/api/users/:path*",
    "/api/ai/:path*",
    "/api/recommendations",
  ],
}

