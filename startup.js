export function startupError(error) {
    if (error.code !== 'EADDRINUSE') throw error
    console.error(`Port ${error.port} is already in use. Check http://127.0.0.1:${error.port} in your browser.`)
    console.error('To restart, press Ctrl+C in the terminal running that server, then retry.')
    process.exit(1)
}
