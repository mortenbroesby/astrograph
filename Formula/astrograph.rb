class Astrograph < Formula
  desc "Local source retrieval for coding agents"
  homepage "https://github.com/mortenbroesby/astrograph"
  url "https://codeload.github.com/mortenbroesby/astrograph/tar.gz/bfa7ba78f66c4a3451226793af01acc57e2beea3"
  version "0.1.0"
  sha256 "5659d62086656241e2b8f75caf76ebc0631f995c5da8cd867ec393e2304f8698"
  license "MIT"

  depends_on "rust" => :build

  def install
    system "cargo", "install", *std_cargo_args
  end

  test do
    assert_equal "astrograph #{version}", shell_output("#{bin}/astrograph --version").strip
  end
end
