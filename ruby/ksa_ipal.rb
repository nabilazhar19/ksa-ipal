# encoding: UTF-8
# ksa-ipal: sambungan SketchUp untuk skill ksa-ipal. Tidak membuka port jaringan; perintah lewat file di folder milik user ini.
require 'sketchup.rb'
require 'extensions.rb'

module KSAIpal
  unless defined?(EXT)
    EXT = SketchupExtension.new('ksa-ipal', File.join(File.dirname(__FILE__), 'ksa_ipal', 'jembatan'))
    EXT.version = '1.0.0'
    EXT.creator = 'ksa-ipal'
    EXT.description = 'Membangun model IPAL dan file LayOut dari data proyek ksa-ipal.'
    Sketchup.register_extension(EXT, true)
  end
end
