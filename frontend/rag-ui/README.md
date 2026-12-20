# PixAssis web client

This Next.js client displays search and answer streams from the PixAssis FastAPI
service. NextAuth provides web sessions with a MongoDB adapter. The interface
stores visible conversation history in the browser.

## Development

1. Start the API and MongoDB using the [project setup guide](../../readme.md).
2. Copy `.env.example` to `.env.local` in this directory. Configure local
   MongoDB, the NextAuth secret, and the OAuth provider you intend to use.
3. Install dependencies and start the UI.

```sh
npm ci
npm run dev
```

The UI defaults to port 3000. The streaming hook connects to the local API on
port 8000 and reads plain-text chunks over HTTP. Use an authorized provider key
on the API server for actual generation. Keep provider credentials out of the
browser and out of Git.

## Verification

```sh
npm run lint
npm run build
npm run start
```

Open the UI, verify that the selected OAuth provider can return to the local
origin, and submit a query against the starter corpus. Clear history and reload
the page to verify that the current client action clears browser-local history.
See [architecture and limits](../../docs/ARCHITECTURE.md) for the boundary
between the web session and the development API.
