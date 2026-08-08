import { useState } from 'react'
import { Modal, Upload, message } from 'antd'
import { InboxOutlined } from '@ant-design/icons'
import type { UploadProps } from 'antd'
import { uploadDocument } from '../../api/documents'

const { Dragger } = Upload

interface UploadModalProps {
  open: boolean
  onClose: () => void
  onSuccess: () => void
}

export default function UploadModal({ open, onClose, onSuccess }: UploadModalProps) {
  const [uploading, setUploading] = useState(false)

  const props: UploadProps = {
    name: 'file',
    multiple: false,
    accept: '.pdf,.txt,.md,.csv,.json,.docx,.xlsx',
    showUploadList: true,
    beforeUpload: (file) => {
      const maxSize = 50 * 1024 * 1024 // 50MB
      if (file.size > maxSize) {
        message.error('文件大小不能超过 50MB')
        return false
      }
      return true
    },
    customRequest: async ({ file, onSuccess: onUploadSuccess, onError }) => {
      setUploading(true)
      try {
        const doc = await uploadDocument(file as File)
        if (onUploadSuccess) onUploadSuccess(doc)
        onSuccess()
      } catch (err: unknown) {
        const msg =
          (err as { response?: { data?: { detail?: string } } })?.response?.data?.detail
        if (onError) onError(new Error(msg || '上传失败'))
        message.error(msg || '上传失败')
      } finally {
        setUploading(false)
      }
    },
  }

  return (
    <Modal
      title="上传文档"
      open={open}
      onCancel={onClose}
      footer={null}
      destroyOnClose
    >
      <Dragger {...props} disabled={uploading}>
        <p className="ant-upload-drag-icon">
          <InboxOutlined />
        </p>
        <p className="ant-upload-text">点击或拖拽文件到此区域上传</p>
        <p className="ant-upload-hint">
          支持 PDF、Word(.docx)、Excel(.xlsx)、CSV、JSON、Markdown(.md)、TXT 格式，单文件不超过 50MB
        </p>
      </Dragger>
    </Modal>
  )
}
