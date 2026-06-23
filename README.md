# Aplikacja do przegladow

Sample runnable inspection review application built with dependency-free Node.js and plain browser assets.

## Requirements

- Node.js 18 or newer

## Run the application

```bash
npm start
```

The app starts at <http://localhost:3000>.

You can choose a different port:

```bash
PORT=4000 npm start
```

## Development

Run the server with Node's watch mode:

```bash
npm run dev
```

## Tests

```bash
npm test
```

## Project structure

```text
public/          Browser UI served by the app
src/server.js    Node HTTP server and sample API
test/            Node test runner tests
```
