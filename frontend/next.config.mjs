/** @type {import('next').NextConfig} */
const nextConfig = {
    devIndicators: false, // keep demo recordings and screenshots clean
    images: {
      remotePatterns: [
        {
          protocol: "https",
          hostname: "hebbkx1anhila5yf.public.blob.vercel-storage.com",
        },
      ],
    },
  };
  
  export default nextConfig;
  