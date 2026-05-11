import type { NextAuthOptions } from "next-auth";
import CredentialsProvider from "next-auth/providers/credentials";

import { getBackendBaseUrl } from "@/lib/backend-url";

type BackendTokenResponse = {
  access_token: string;
  token_type: string;
  role: string;
  name?: string | null;
  email?: string | null;
};

async function authenticateAdmin(
  username: string,
  password: string
) {
  try {
    const response = await fetch(
      `${getBackendBaseUrl()}/token`,
      {
        method: "POST",
        headers: {
          "Content-Type":
            "application/x-www-form-urlencoded",
        },
        body: new URLSearchParams({
          username,
          password,
        }),
        cache: "no-store",
      }
    );

    if (!response.ok) {
      return null;
    }

    return (await response.json()) as BackendTokenResponse;
  } catch (error) {
    console.error("Admin auth error:", error);
    return null;
  }
}

async function authenticateEmployee(
  login: string,
  password: string
) {
  try {
    const response = await fetch(
      `${getBackendBaseUrl()}/auth/employee-login`,
      {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          login,
          password,
        }),
        cache: "no-store",
      }
    );

    if (!response.ok) {
      return null;
    }

    return (await response.json()) as BackendTokenResponse;
  } catch (error) {
    console.error("Employee auth error:", error);
    return null;
  }
}

export const authOptions: NextAuthOptions = {
  secret: process.env.NEXTAUTH_SECRET,

  session: {
    strategy: "jwt",
  },

  providers: [
    CredentialsProvider({
      id: "admin-credentials",
      name: "Admin Login",

      credentials: {
        username: {
          label: "Username",
          type: "text",
        },

        password: {
          label: "Password",
          type: "password",
        },
      },

      async authorize(credentials) {
        if (
          !credentials?.username ||
          !credentials?.password
        ) {
          return null;
        }

        const data = await authenticateAdmin(
          credentials.username,
          credentials.password
        );

        if (!data) {
          return null;
        }

        return {
          id: credentials.username,
          name:
            data.name ??
            credentials.username,
          email:
            data.email ?? undefined,
          accessToken:
            data.access_token,
          role: data.role,
        };
      },
    }),

    CredentialsProvider({
      id: "employee-password",
      name: "Employee Login",

      credentials: {
        login: {
          label: "Username or Email",
          type: "text",
        },

        password: {
          label: "Password",
          type: "password",
        },
      },

      async authorize(credentials) {
        if (
          !credentials?.login ||
          !credentials?.password
        ) {
          return null;
        }

        const data =
          await authenticateEmployee(
            credentials.login,
            credentials.password
          );

        if (!data) {
          return null;
        }

        return {
          id:
            data.email ??
            credentials.login,

          name:
            data.name ??
            credentials.login,

          email:
            data.email ?? undefined,

          accessToken:
            data.access_token,

          role: data.role,
        };
      },
    }),
  ],

  callbacks: {
    async jwt({ token, user }) {
      if (user) {
        token.accessToken =
          user.accessToken;

        token.role = user.role;

        token.email =
          user.email ?? undefined;

        token.name =
          user.name ?? undefined;
      }

      return token;
    },

    async session({ session, token }) {
      session.accessToken =
        token.accessToken as string;

      session.role =
        token.role as string;

      if (session.user) {
        session.user.email =
          (token.email as
            | string
            | undefined) ?? undefined;

        session.user.name =
          (token.name as
            | string
            | undefined) ?? undefined;
      }

      return session;
    },
  },

  pages: {
    signIn: "/login",
  },
};
