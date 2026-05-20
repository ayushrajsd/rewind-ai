import { useState, useEffect } from 'react'
import Header from './components/Header'
import UploadPanel from './components/UploadPanel'
import QueryPanel from './components/QueryPanel'
import { fetchClasses } from './api'

export default function App() {
  const [classes, setClasses] = useState([])
  const [chunkCounts, setChunkCounts] = useState({}) // { className: count }
  const [selectedClass, setSelectedClass] = useState('')

  useEffect(() => {
    fetchClasses()
      .then((data) => {
        setClasses(data.classes)
        if (data.classes.length > 0) setSelectedClass(data.classes[0])
      })
      .catch(() => {}) // backend not yet running — silent fail on load
  }, [])

  const handleIngested = (className, chunksAdded) => {
    setClasses((prev) => {
      if (prev.includes(className)) return prev
      return [...prev, className]
    })
    setChunkCounts((prev) => ({
      ...prev,
      [className]: (prev[className] || 0) + chunksAdded,
    }))
    setSelectedClass(className)
  }

  return (
    <>
      <Header />
      <main className="main">
        <UploadPanel
          classes={classes}
          chunkCounts={chunkCounts}
          onIngested={handleIngested}
        />
        <QueryPanel
          classes={classes}
          selectedClass={selectedClass}
          onSelectClass={setSelectedClass}
        />
      </main>
    </>
  )
}
