import NextAuth from "next-auth";

declare module "next-auth" {
  interface Session {
    user: {
      id: string; // ✅ Agrega el ID
      name?: string | null;
      email?: string | null;
      image?: string | null;
    };
  }
}
