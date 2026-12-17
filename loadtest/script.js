import http from 'k6/http';
import { check, sleep } from 'k6';
import { Rate } from 'k6/metrics';

const BASE_URL = __ENV.BASE_URL || 'http://localhost:8000';
const USERS = Number(__ENV.USERS || 50);
const PAUSE = 0.3;

export const options = {
  stages: [
    { duration: '3m', target: USERS },
    { duration: '5m', target: USERS },
    { duration: '2m', target: 0 },
  ],
  summaryTrendStats: ['avg', 'med', 'p(95)', 'p(99)', 'max'],
  thresholds: { http_req_failed: ['rate<0.01'] },
};

const cacheHits = new Rate('cache_hits');

const jsonHeaders = { 'Content-Type': 'application/json' };

function dbSelects() {
  return http.get(`${BASE_URL}/stats/db`).json('com_select');
}

export function setup() {
  const author = http.post(`${BASE_URL}/authors`, JSON.stringify({ name: 'k6 author' }), { headers: jsonHeaders });
  return { authorId: author.json('id'), selectsBefore: dbSelects() };
}

function read(path, name) {
  const res = http.get(`${BASE_URL}${path}`, { tags: { name } });
  check(res, { 'read 200': (r) => r.status === 200 });
  sleep(PAUSE);
  return res;
}

function listPosts() {
  const res = read('/posts', 'GET /posts');
  const cache = res.headers['X-Cache'];
  if (cache) cacheHits.add(cache === 'HIT');
  return res.status === 200 ? res.json() : [];
}

function randomId(posts, fallback) {
  return posts.length ? posts[Math.floor(Math.random() * posts.length)].id : fallback;
}

export default function ({ authorId }) {
  const created = http.post(
    `${BASE_URL}/posts`,
    JSON.stringify({ title: `post ${__VU}-${__ITER}`, body: 'Load test post', author_id: authorId }),
    { headers: jsonHeaders, tags: { name: 'POST /posts' } },
  );
  check(created, { 'create 201': (r) => r.status === 201 });
  sleep(PAUSE);
  if (created.status !== 201) return;
  const postId = created.json('id');

  const posts = listPosts();
  read(`/posts/${postId}`, 'GET /posts/{id}');
  read(`/authors/${authorId}`, 'GET /authors/{id}');
  listPosts();
  read(`/posts/${randomId(posts, postId)}`, 'GET /posts/{id}');
  listPosts();
  read(`/posts/${postId}`, 'GET /posts/{id}');
  read(`/posts/${randomId(posts, postId)}`, 'GET /posts/{id}');
  read(`/authors/${authorId}`, 'GET /authors/{id}');
}

export function teardown({ selectsBefore }) {
  console.log(`SELECT-запитів до бази за прогін: ${dbSelects() - selectsBefore}`);
}
