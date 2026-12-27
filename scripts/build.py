"""Regenerate all static pages from site/content."""
import render_blog
import render_courses
import render_gallery
import render_home
import render_publications

if __name__ == "__main__":
    render_home.render()
    render_publications.render()
    render_courses.render()
    render_blog.render()
    render_gallery.render()
