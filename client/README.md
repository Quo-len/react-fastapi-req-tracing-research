# Requirements Traceability - Client

## 🖥 Overview

The frontend of the Requirements Traceability Tool is a modern React application built with Vite and TypeScript. It provides an intuitive interface for managing projects, running tracing algorithms, and visualizing complex relationships between requirements.

## 🛠 Tech Stack

- **Framework:** [React 19](https://react.dev/)
- **Build Tool:** [Vite](https://vitejs.dev/)
- **Styling:** [Tailwind CSS 4](https://tailwindcss.com/)
- **State & Routing:** [React Router 7](https://reactrouter.com/)
- **Visualization:** [React Flow](https://reactflow.dev/) (Graphs), [D3-force](https://d3js.org/d3-force) & [Dagre](https://github.com/dagrejs/dagre) (Layouts)
- **Icons:** [Lucide React](https://lucide.dev/)
- **HTTP Client:** [Axios](https://axios-http.com/)

## ✨ Features

- **Dynamic Dashboards:** Overview of projects and tracing stats.
- **Interactive Matrix:** Filterable and editable traceability matrix.
- **Advanced Graphing:** Auto-layout graph visualization of requirement dependencies.
- **Responsive Design:** Built with a mobile-first approach using Tailwind.

## 🚀 Getting Started

### Installation

```bash
npm install
```

### Development

```bash
npm run dev
```

### Build

```bash
npm run build
```

## ⚙️ Environment Variables

Create a `.env` file in the `client` directory (or copy `.env.example`):

```bash
cp .env.example .env
```

```env
# Backend API Base URL
VITE_API_URL=http://localhost:8000
```

| Variable       | Required | Default                 | Description                             |
| :------------- | :------- | :---------------------- | :-------------------------------------- |
| `VITE_API_URL` | No       | `http://localhost:8000` | Base URL of the FastAPI backend service |
