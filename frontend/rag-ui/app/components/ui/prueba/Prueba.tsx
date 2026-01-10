"use client";
import { signIn, signOut, useSession } from "next-auth/react";

export default function Prueba() {
  const { data: session, status } = useSession();

  if (status === "loading") {
    return <div>Cargando...</div>;
  }

  if (session) {
    return (
      <div className="p-8">
        <h1 className="text-2xl mb-4">¡Bienvenido!</h1>
        <p>Hola {session.user?.name}!</p>
        <p>Email: {session.user?.email}</p>
        <button
          onClick={() => signOut()}
          className="mt-4 bg-red-500 text-white px-4 py-2 rounded"
        >
          Cerrar Sesión
        </button>
      </div>
    );
  }

  return (
    <div className="flex flex-col items-center justify-center min-h-screen gap-4">
      <h1 className="text-3xl mb-8">Iniciar Sesión</h1>
      <button
        onClick={() => signIn("google")}
        className="bg-blue-500 text-white px-6 py-3 rounded-lg"
      >
        🔵 Login con Google
      </button>
      <button
        onClick={() => signIn("github")}
        className="bg-gray-800 text-white px-6 py-3 rounded-lg"
      >
        ⚫ Login con GitHub
      </button>
    </div>
  );
}
