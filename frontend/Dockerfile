# =========================
# Build Stage
# =========================
FROM node:20-alpine AS builder

WORKDIR /app

# Copy package files
COPY package*.json ./

# Install dependencies
RUN npm install

# Copy all source code
COPY . .

# Build Next.js app
RUN npm run build

# =========================
# Production Stage
# =========================
FROM node:20-alpine

WORKDIR /app

ENV NODE_ENV=production

# Copy package files
COPY --from=builder /app/package*.json ./

# Copy Next.js build output
COPY --from=builder /app/.next ./.next

# Copy public assets
COPY --from=builder /app/public ./public

# Copy node_modules
COPY --from=builder /app/node_modules ./node_modules

# Copy ALL application source files
COPY --from=builder /app/app ./app
COPY --from=builder /app/lib ./lib
COPY --from=builder /app/components ./components
COPY --from=builder /app/types ./types

# Copy config files
COPY --from=builder /app/next.config.ts ./
COPY --from=builder /app/tsconfig.json ./

# Optional scripts folder
COPY --from=builder /app/scripts ./scripts

# Expose Next.js port
EXPOSE 3000

# Start Next.js
CMD ["npm", "start"]
